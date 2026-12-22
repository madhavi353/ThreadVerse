import streamlit as st
import hashlib

from io import BytesIO

from modules.image_processor import process_image

from modules.string_art import (
    generate_string_art,
    render_string_art
)

from modules.handmade_art import (
    generate_handmade_art,
    render_handmade_art,
    prepare_detailed_photo
)

st.set_page_config(
    page_title="ThreadVerse",
    page_icon="🧵",
    layout="wide"
)


# Website design

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        135deg,
        #080808,
        #151515,
        #202020
    );
}

h1, h2, h3 {
    color: #ffffff !important;
}

[data-testid="stSidebar"] {
    background-color: #121212;
}

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(
        90deg,
        #eeeeee,
        #aaaaaa
    );
    color: #111111;
    border: none;
    border-radius: 12px;
    padding: 12px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


st.title("🧵 ThreadVerse")

st.subheader(
    "Turn Photographs Into Handmade Thread Art"
)

st.caption(
    "Every thread tells a story."
)


# Sidebar settings

with st.sidebar:

    st.header("⚙️ Art Settings")

    style = st.selectbox(
        "Art Style",
        [
            "Handmade White Thread",
            "Classic Black Thread"
        ]
    )

    handmade = style == "Handmade White Thread"

    num_nails = st.slider(
        "Number of Border Nails",
        60, 300,
        120 if handmade else 180,
        step=20
    )

    num_threads = st.slider(
        "Number of Threads",
        500,
        30000,
        18000 if handmade else 2000,
        step=500
    )

    thread_strength = st.slider(
        "Thread Strength",
        5, 50, 20
    )

    opacity = st.slider(
        "Thread Opacity",
        10, 100,
        80 if handmade else 35
    )

    if handmade:

        detail = st.slider(
            "Local Detail",
            0, 100, 85
        )

        thickness = st.slider(
            "Thread Thickness",
            0.5, 2.5, 1.0,
            step=0.1
        )

        interior_pins = st.checkbox(
            "Show Interior Nails",
            value=True
        )

        invert = st.checkbox(
            "Invert Light and Shadow",
            value=False
        )

    output_size = st.selectbox(
        "Image Resolution",
        [800, 1200, 1600, 2000, 2400],
        index=3
    )


# Upload photograph

uploaded_file = st.file_uploader(
    "Upload Your Photograph",
    type=["jpg", "jpeg", "png", "webp"]
)


if uploaded_file is not None:

    try:

        if handmade:
            original = prepare_detailed_photo(
                uploaded_file,
                size=640
            )
            darkness = None
        else:
            original, darkness = process_image(
                uploaded_file
            )

    except Exception:

        st.error(
            "Unable to open image. Try another JPG or PNG."
        )

        st.stop()

    settings = (
        style,
        num_nails,
        num_threads,
        thread_strength,
        opacity,
        output_size,
        (
            detail,
            thickness,
            interior_pins,
            invert
        ) if handmade else None
    )

    art_key = (
        hashlib.sha256(
            uploaded_file.getvalue()
        ).hexdigest(),
        settings
    )

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Original Photograph")

        st.image(
            original,
            use_container_width=True
        )

    if st.button(
        "✨ Generate Thread Art",
        use_container_width=True
    ):

        progress = st.progress(0.0)

        with st.spinner(
            "Weaving your handmade masterpiece..."
        ):

            if handmade:

                nails, connections = generate_handmade_art(
                    original,
                    num_nails=num_nails,
                    num_threads=num_threads,
                    thread_strength=thread_strength,
                    detail=detail,
                    invert=invert,
                    progress_callback=progress.progress
                )

                artwork = render_handmade_art(
                    nails,
                    connections,
                    num_border_nails=num_nails,
                    source_size=original.width,
                    output_size=output_size,
                    opacity=opacity,
                    thickness=thickness,
                    interior_pins=interior_pins
                )

            else:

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
                    source_size=original.width,
                    output_size=output_size,
                    opacity=round(opacity * 2.55)
                )

            st.session_state["artwork"] = artwork

            st.session_state["nails"] = nails

            st.session_state["connections"] = connections

            st.session_state["art_key"] = art_key

        progress.empty()

        st.success("Your thread art is ready!")

    if st.session_state.get("art_key") == art_key:

        artwork = st.session_state["artwork"]

        with col2:

            st.subheader("Generated Thread Art")

            st.image(
                artwork,
                use_container_width=True
            )

        st.divider()

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Border Nails",
            num_nails
        )

        m2.metric(
            "Threads Used",
            len(st.session_state["connections"])
        )

        m3.metric(
            "Resolution",
            f"{artwork.width} × {artwork.height}"
        )

        buffer = BytesIO()

        artwork.save(
            buffer,
            format="PNG"
        )

        st.download_button(
            "⬇ Download Thread Art",
            data=buffer.getvalue(),
            file_name="threadverse_handmade_art.png",
            mime="image/png",
            use_container_width=True
        )

else:

    st.info(
        "Upload a photograph to create your thread artwork."
    )