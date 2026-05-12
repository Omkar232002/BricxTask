import re
from pathlib import Path
from typing import Optional

import pandas as pd


def format_currency(value: float) -> str:
    return f"₹{value:,.0f}"


def parse_numeric_amount(text: str) -> Optional[float]:
    text = text.lower().strip()
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(lakhs?|lakh|crores?|crore|cr|k|thousand|₹|inr)?", text)
    if not match:
        return None

    amount = float(match.group(1))
    unit = match.group(2)
    if unit:
        unit = unit.lower()
        if unit.startswith("lakh") or unit.startswith("lakhs"):
            return amount * 100_000
        if unit.startswith("crore") or unit == "cr":
            return amount * 10_000_000
        if unit == "k" or unit.startswith("thousand"):
            return amount * 1_000
        return amount
    return amount


class CustomerChatProcessor:
    def __init__(self, excel_path: str):
        self.source_path = Path(excel_path)
        self.df = self._load_data(self.source_path)
        self.locations = set(self.df["location"].dropna().astype(str).str.lower())
        self.properties = set(self.df["property_type"].dropna().astype(str).str.lower())
        self.intent_statuses = {"connected", "call back later"}

    def _load_data(self, path: Path) -> pd.DataFrame:
        df = pd.read_excel(path)
        df.columns = [str(col).strip().lower().replace(" ", "_").replace("-", "_") for col in df.columns]

        if "budget_(inr)" in df.columns:
            df["budget_inr"] = pd.to_numeric(df["budget_(inr)"], errors="coerce")
        elif "budget" in df.columns:
            df["budget_inr"] = pd.to_numeric(df["budget"], errors="coerce")
        else:
            df["budget_inr"] = pd.to_numeric(df.select_dtypes(include=["number"]).iloc[:, 0], errors="coerce")

        for col in ["location", "property_type", "name", "last_call_status", "expected_possession"]:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()

        if "last_call_connected_time" in df.columns:
            df["last_call_connected_time"] = pd.to_datetime(df["last_call_connected_time"], errors="coerce")

        return df

    def _extract_property(self, query: str) -> Optional[str]:
        for prop in self.properties:
            if prop in query:
                return prop
        match = re.search(r"(\d+bhk)", query)
        if match:
            return match.group(1)
        return None

    def _extract_location(self, query: str) -> Optional[str]:
        if "pune" in query:
            return "pune"
        for location in self.locations:
            if location in query:
                return location
        return None

    def _filter_by_budget(self, query: str):
        amount = parse_numeric_amount(query)
        if amount is None:
            return None
        if "below" in query or "less than" in query or "under" in query or "underneath" in query:
            return self.df[self.df["budget_inr"] < amount]
        return self.df[self.df["budget_inr"] > amount]

    def _format_rows(self, df: pd.DataFrame, limit: int = 20) -> str:
        display_columns = [col for col in ["name", "budget_inr", "property_type", "location", "last_call_status"] if col in df.columns]
        if df.empty:
            return "No matching customers found."
        table = df[display_columns].head(limit).copy()
        if "budget_inr" in table.columns:
            table["budget_inr"] = table["budget_inr"].apply(lambda v: format_currency(v) if pd.notna(v) else "-")
        return table.to_string(index=False)

    def answer(self, query: str) -> str:
        if not query or not query.strip():
            return "Please ask a question about the customer lead data."

        q = query.lower().strip()

        if any(keyword in q for keyword in ["average budget", "mean budget", "avg budget"]):
            avg = self.df["budget_inr"].mean()
            med = self.df["budget_inr"].median()
            return (
                f"Average budget: {format_currency(avg)}\n"
                f"Median budget: {format_currency(med)}\n"
                f"Available leads: {len(self.df)}"
            )

        if any(keyword in q for keyword in ["high-intent", "high intent", "hot lead", "high intent customers"]):
            high_intent = self.df[self.df["last_call_status"].astype(str).str.lower().isin(self.intent_statuses)]
            if high_intent.empty:
                return "No high-intent customers were found in the dataset."
            total = len(high_intent)
            avg_budget = high_intent["budget_inr"].mean()
            top_locations = high_intent["location"].value_counts().head(5).to_dict()
            summary_lines = [f"High-intent customers: {total}", f"Average budget: {format_currency(avg_budget)}", "Top locations:"]
            for location, count in top_locations.items():
                summary_lines.append(f"  - {location}: {count}")
            summary_lines.append("\nSample high-intent customers:")
            summary_lines.append(self._format_rows(high_intent))
            return "\n".join(summary_lines)

        if any(keyword in q for keyword in ["how many", "count", "number of", "total"]) and "budget" in q:
            filtered = self._filter_by_budget(q)
            if filtered is None:
                return "I could not parse the budget amount. Please specify an amount like '90 lakhs'."
            amount = parse_numeric_amount(q)
            relation = "above" if not any(word in q for word in ["below", "under", "less than"]) else "below"
            return (
                f"Customers with budget {relation} {format_currency(amount)}: {len(filtered)}\n"
                f"Example leads:\n{self._format_rows(filtered)}"
            )

        if any(keyword in q for keyword in ["list", "show", "give", "find"]) and "2bhk" in q or "3bhk" in q or "bhk" in q:
            property_type = self._extract_property(q)
            location = self._extract_location(q)
            df = self.df
            if property_type:
                df = df[df["property_type"].astype(str).str.lower().str.contains(property_type)]
            if location and location != "pune":
                df = df[df["location"].astype(str).str.lower().str.contains(location)]
            if df.empty:
                return "No matching customers found for that property type and location."
            header = f"Customers looking for {property_type or 'specified property'}"
            if location and location != "pune":
                header += f" in {location.title()}"
            header += f": {len(df)}\n"
            return header + self._format_rows(df)

        if "budget" in q and any(word in q for word in ["above", "over", "greater than", "more than"]):
            filtered = self._filter_by_budget(q)
            if filtered is None:
                return "Please provide a valid budget amount like '90 lakhs'."
            return f"{len(filtered)} customers have budget above the specified threshold.\n{self._format_rows(filtered)}"

        if any(keyword in q for keyword in ["top locations", "location distribution", "locations"]):
            counts = self.df["location"].value_counts().head(10)
            lines = ["Top locations by lead count:"] + [f"{loc}: {count}" for loc, count in counts.items()]
            return "\n".join(lines)

        return (
            "I could not understand that question exactly. "
            "Try asking about budget, property type, location, average budget, or high-intent customers."
        )


def main():
    processor = CustomerChatProcessor("pune_real_estate_leads_updated.xlsx")
    print("Chat with Customer Data")
    print("Ask questions like: 'How many customers have budget above 90 lakhs?' or 'List customers looking for 2BHK in Pune'.")
    while True:
        query = input("\nYour question (or type exit): ")
        if query.strip().lower() in {"exit", "quit", "q"}:
            print("Goodbye!")
            break
        print("\n" + processor.answer(query) + "\n")


if __name__ == "__main__":
    main()
