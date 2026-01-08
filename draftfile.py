import streamlit as st
import google.generativeai as genai
from PIL import Image
import io

# --- 1. CONFIGURATION & SECRETS ---
st.set_page_config(page_title="Physics Visualizer 2026", layout="wide")

# Get Admin Key from secrets.toml
ADMIN_KEY = st.secrets.get("AIzaSyBdulTjPxcXzFkP3gAVppKRnTRqJdYqOKI")

with st.sidebar:
    st.title("⚙️ Connection Settings")
    user_key = st.text_input("Enter your Gemini API Key (Optional)", type="password", 
                             help="If left blank, the app uses the Admin quota.")
    
    # Priority Logic: Use User Key if provided, else use Admin Key
    final_api_key = user_key if user_key else ADMIN_KEY
    
    if final_api_key:
        genai.configure(api_key=final_api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        status_color = "green" if user_key else "blue"
        st.success(f"Connected via {'User' if user_key else 'Admin'} Key")
    else:
        st.error("No API Key detected. Please provide a key to continue.")
        st.stop()

# --- 2. STYLING ---
st.markdown("""
    <style>
    .stButton>button { width: 100%; border-radius: 10px; height: 3em; font-weight: bold; }
    .solution-box { background-color: #f0f2f6; padding: 20px; border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. HELPER FUNCTIONS ---
def optimize_image(img):
    """Resizes image to manage token limits and speed up processing."""
    img = img.convert("RGB")
    img.thumbnail((1024, 1024))
    return img

@st.cache_data(show_spinner=False, ttl=3600)
def get_ai_analysis(image_bytes, prompt, key_id):
    """
    Calls Gemini and caches result. 
    key_id is passed just to ensure cache refreshes if keys change.
    """
    img = Image.open(io.BytesIO(image_bytes))
    response = model.generate_content([prompt, img])
    return response.text

# --- 4. APP STATE ---
if 'step' not in st.session_state:
    st.session_state.step = 'home'
if 'image_bytes' not in st.session_state:
    st.session_state.image_bytes = None

# --- 5. MAIN NAVIGATION ---
if st.session_state.step == 'home':
    st.title("⚛️ Physics Visualizer 2026")
    st.caption("Upload a physics problem to see an explanation, diagram, and solution.")
    
    col1, col2 = st.tabs(["📤 Upload from Device", "📸 Camera Scan"])
    
    with col1:
        uploaded_file = st.file_uploader("Choose an image...", type=["jpg", "jpeg", "png"])
        if uploaded_file:
            img = optimize_image(Image.open(uploaded_file))
            buf = io.BytesIO()
            img.save(buf, format="JPEG")
            st.session_state.image_bytes = buf.getvalue()
            st.session_state.step = 'process'
            st.rerun()

    with col2:
        cam_image = st.camera_input("Take a photo of the problem")
        if cam_image:
            img = optimize_image(Image.open(cam_image))
            buf = io.BytesIO()
            img.save(buf, format="JPEG")
            st.session_state.image_bytes = buf.getvalue()
            st.session_state.step = 'process'
            st.rerun()

elif st.session_state.step == 'process':
    st.title("🔍 Analyzing Problem")
    
    col_left, col_right = st.columns([1, 1])
    
    with col_left:
        st.image(st.session_state.image_bytes, use_container_width=True)
        if st.button("⬅️ Back / Reset"):
            st.session_state.step = 'home'
            st.rerun()

    with col_right:
        if st.button("🚀 Analyze & Solve"):
            with st.spinner("Gemini 2.5 Flash is calculating..."):
                prompt = """
                Analyze this physics problem carefully.
                1. [EXPLANATION]: Explain the concept (e.g., Newton's 2nd Law, Kinematics) clearly.
                2. [SVG]: Create a clear SVG diagram (width: 100%, height: 250px) representing the physical setup.
                3. [SOLUTION]: Step-by-step mathematical derivation using LaTeX.
                Ensure output follows these exact bracketed headers.
                """
                
                try:
                    # Use unique image_bytes as cache key
                    res_text = get_ai_analysis(st.session_state.image_bytes, prompt, final_api_key)
                    
                    # Logic to parse the response
                    if "[SVG]" in res_text and "[SOLUTION]" in res_text:
                        exp = res_text.split("[EXPLANATION]")[1].split("[SVG]")[0]
                        svg = res_text.split("[SVG]")[1].split("[SOLUTION]")[0]
                        sol = res_text.split("[SOLUTION]")[1]

                        st.subheader("What's happening?")
                        st.info(exp)

                        st.subheader("Visual Diagram")
                        st.components.v1.html(f"<div style='background:white; border-radius:10px; padding:10px;'>{svg}</div>", height=270)

                        st.subheader("Solution")
                        st.markdown(sol)
                    else:
                        st.markdown(res_text) # Fallback
                        
                except Exception as e:
                    if "429" in str(e):
                        st.error("Quota Exceeded! The current API key has reached its limit. Please wait a minute or enter your own key in the sidebar.")
                    else:
                        st.error(f"Error: {e}")