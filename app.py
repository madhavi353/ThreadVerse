
import streamlit as st
from io import BytesIO

from modules.image_processor import process_image

from modules.string_art import (
    generate_string_art,
    render_string_art
)


st.set_page_config(
    page_title="ThreadVerse",
    page_icon="🧵",
    layout="wide"
)


# ---------------------------------
# CUSTOM WEBSITE DESIGN
# ---------------------------------

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        135deg,
        #070b16,
        #101b32,
        #171029
    );
    color: white;
}

h1, h2, h3 {
    color: #d8b4fe !important;
}

.stButton > button {
    background: linear-gradient(
        90deg,
        #7c3aed,
        #db2777
    );
    color: white;
    border: none;
    border-radius: 12px;
    padding: 12px;
    font-weight: bold;
}

[data-testid="stSidebar"] {
    background-color: #111827;
}

</style>
""", unsafe_allow_html=True)


st.title("🧵 ThreadVerse")

st.subheader(
    "Turn Your Photographs Into Beautiful String Art"
)

st.caption(
    "Thousands of threads. One beautiful masterpiece."
)


# ---------------------------------
# SIDEBAR SETTINGS
# ---------------------------------

with st.sidebar:

    st.header("⚙️ Art Settings")

    num_nails = st.slider(
        "Number of nails",
        60, 300, 180,
        step=20
    )

    num_threads = st.slider(
        "Number of threads",
        500, 5000, 2000,
        step=500
    )

    thread_strength = st.slider(
        "Thread strength",
        5, 50, 20
    )

    opacity = st.slider(
        "Thread opacity",
        10, 100, 35
    )

    output_size = st.selectbox(
        "Image resolution",
        [800, 1200, 1600, 2000],
        index=1
    )


# ---------------------------------
# IMAGE UPLOAD
# ---------------------------------

uploaded_file = st.file_uploader(
    "Upload your photograph",
    type=["jpg", "jpeg", "png", "webp"]
)


if uploaded_file is not None:

    original, darkness = process_image(
        uploaded_file
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Original Image")

        st.image(
            original,
            use_container_width=True
        )

    if st.button(
        "✨ Generate String Art",
        use_container_width=True
    ):

        progress = st.progress(0.0)

        with st.spinner(
            "Creating your masterpiece..."
        ):

            nails, connections = generate_string_art(
                darkness,
                num_nails=num_nails,
                num_threads=num_threads,
                thread_strength=thread_strength,
                progress_callback=progress.progress
            )

            artwork = render_string_art(
                nails,
                connections,
                output_size=output_size,
                opacity=opacity
            )

            st.session_state["artwork"] = artwork
            st.session_state["nails"] = nails
            st.session_state["connections"] = connections

        progress.empty()

        st.success("Your string art is ready!")


    if "artwork" in st.session_state:

        artwork = st.session_state["artwork"]

        with col2:

            st.subheader("Generated String Art")

            st.image(
                artwork,
                use_container_width=True
            )

        st.divider()

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Nails",
            len(st.session_state["nails"])
        )

        m2.metric(
            "Threads",
            len(st.session_state["connections"])
        )

        m3.metric(
            "Resolution",
            f"{artwork.width} × {artwork.height}"
        )

        # Download image

        buffer = BytesIO()

        artwork.save(
            buffer,
            format="PNG"
        )

        st.download_button(
            "⬇ Download String Art",
            data=buffer.getvalue(),
            file_name="threadverse_art.png",
            mime="image/png",
            use_container_width=True
        )

else:

    st.info(
        "Upload a photograph to begin your artwork."
    )

