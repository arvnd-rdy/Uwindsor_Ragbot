import streamlit as st
import requests

# Constants
API_URL = "http://127.0.0.org:8000/ask" # We will use localhost when testing locally

st.set_page_config(
    page_title="UWindsor AI Advisor",
    page_icon="🎓",
    layout="centered"
)


st.title("🎓 UWindsor Academic Advisor (AI)")
st.caption("Ask me about Important Dates, Fees, and Residence!")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! I am the UWindsor AI Advisor. What can I help you with today?"}
    ]

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input
if prompt := st.chat_input("Ask a question (e.g., 'What is the drop deadline?')"):
    
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)

    # Display assistant response in chat message container
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("Thinking...")
        
        try:
            # Call the FastAPI backend
            response = requests.post("http://localhost:8000/ask", json={"question": prompt})
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "No answer provided.")
                sources = data.get("sources", [])
                
                # Format the response
                formatted_response = f"{answer}"
                
                if sources and len(sources) > 0:
                    source_links = "\n".join([f"- [{url}]({url})" for url in sources])
                    formatted_response += f"\n\n**Sources:**\n{source_links}"
                
                # Display the response
                message_placeholder.markdown(formatted_response)
                
                # Add assistant response to chat history
                st.session_state.messages.append({"role": "assistant", "content": formatted_response})
            else:
                error_msg = f"Error from backend: HTTP {response.status_code}"
                message_placeholder.markdown(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                
        except requests.exceptions.ConnectionError:
            error_msg = "Could not connect to the backend server. Is it running?"
            message_placeholder.markdown(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
        except Exception as e:
            error_msg = f"An unexpected error occurred: {str(e)}"
            message_placeholder.markdown(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
