import streamlit as st

from chat_customer_data import CustomerChatProcessor


st.set_page_config(page_title="Chat with Customer Data", layout="wide")
st.title("Chat with Customer Data")
st.write("Ask natural language questions about the Pune real estate leads dataset.")

processor = CustomerChatProcessor("pune_real_estate_leads_updated.xlsx")

with st.sidebar:
    st.header("Sample Questions")
    st.write("- How many customers have budget above 90 lakhs?")
    st.write("- List customers looking for 2BHK in Pune")
    st.write("- What is the average budget?")
    st.write("- Give a summary of all high-intent customers")

query = st.text_input("Enter your question", value="How many customers have budget above 90 lakhs?")
if st.button("Answer"):
    if query.strip():
        answer = processor.answer(query)
        st.text(answer)
    else:
        st.warning("Please enter a question.")

st.markdown("---")
st.subheader("Dataset Preview")
st.dataframe(processor.df.head(10))
