import streamlit as st
import requests
import json
import time

API_URL = "http://127.0.0.1:8000/summarize"

st.set_page_config(
    page_title="AI Document Summarizer",
    layout="centered"
)

# Optional small style polish
st.markdown(
    """
    <style>
    .stMetric {text-align: center;}
    .block-container {padding-top: 2rem;}
    </style>
    """,
    unsafe_allow_html=True
)

#Header
st.title("AI Document Summarizer")
st.write("Upload a PDF or TXT file to generate a structured hierarchical summary.")

st.divider()

#File Upload
uploaded_file = st.file_uploader(
    "Upload Document",
    type=["pdf", "txt"]
)

#Generate summary
if uploaded_file and st.button("Generate Summary"):

    start_time = time.time()

    with st.spinner("Generating summary..."):

        try:
            response = requests.post(
                API_URL,
                files={"file": uploaded_file}
            )
        except Exception as e:
            st.error(f"Failed to connect to backend: {e}")
            st.stop()

    if response.status_code != 200:
        st.error("Backend error occurred.")
        st.write(response.text)
        st.stop()

    result = response.json()   

    processing_time = round(time.time() - start_time, 2)

    st.success(f"Summary Generated in {processing_time} seconds")

    st.divider()

    #Metadata
    metadata = result["metadata"]

    st.subheader("Metadata")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Chunks", metadata["total_chunks"])
    col2.metric("Valid Chunks", metadata["valid_chunks"])
    col3.metric("Coverage %", metadata["coverage_percent"])

    st.caption(f"Status: {metadata['status']}")

    st.divider()

    #Executive Summary
    exec_summary = result["executive_summary"]

    st.subheader("Executive Summary")

    st.markdown(f"**TL;DR**  \n{exec_summary['tldr']}")

    st.markdown("**Summary**")
    st.write(exec_summary["summary"])

    if exec_summary["key_points"]:
        st.markdown("**Key Points**")
        for point in exec_summary["key_points"]:
            st.markdown(f"- {point}")

    if exec_summary["risks"]:
        st.markdown("**Risks**")
        for risk in exec_summary["risks"]:
            st.markdown(f"- {risk}")

    if exec_summary["action_items"]:
        st.markdown("**Action Items**")
        for action in exec_summary["action_items"]:
            st.markdown(f"- {action}")

    st.divider()

    #Section Summaries
    st.subheader("Section Summaries")

    for section in result["section_summaries"]:
        with st.expander(f"Section {section['section_id']}"):
            st.markdown(f"**TL;DR:** {section['tldr']}")
            st.write(section["summary"])

            if section["key_points"]:
                st.markdown("**Key Points**")
                for point in section["key_points"]:
                    st.markdown(f"- {point}")

            if section["risks"]:
                st.markdown("**Risks**")
                for risk in section["risks"]:
                    st.markdown(f"- {risk}")

            if section["action_items"]:
                st.markdown("**Action Items**")
                for action in section["action_items"]:
                    st.markdown(f"- {action}")

            if section.get("source_chunks"):
                st.caption(f"Source Chunks: {section['source_chunks']}")

    st.divider()

    
    #Chunk Summaries
    st.subheader("Chunk Summaries")

    for chunk in result["chunk_summaries"]:
        with st.expander(f"Chunk {chunk['chunk_id']}"):
            st.markdown(f"**TL;DR:** {chunk['tldr']}")
            st.write(chunk["summary"])

            if chunk["key_points"]:
                st.markdown("**Key Points**")
                for point in chunk["key_points"]:
                    st.markdown(f"- {point}")

            if chunk["risks"]:
                st.markdown("**Risks**")
                for risk in chunk["risks"]:
                    st.markdown(f"- {risk}")

            if chunk["action_items"]:
                st.markdown("**Action Items**")
                for action in chunk["action_items"]:
                    st.markdown(f"- {action}")

    st.divider()

    
    #download btn
    st.download_button(
        label="Download Full JSON",
        data=json.dumps(result, indent=2),
        file_name="summary_output.json",
        mime="application/json"
    )
