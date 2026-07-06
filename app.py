import streamlit as st
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
from io import BytesIO
from docx import Document

st.set_page_config(page_title="News Extractor", page_icon="📰", layout="centered")

st.title("📰 News Extractor")
st.caption("Type a keyword and get the latest 10 news articles (via Google News RSS).")


@st.cache_data(ttl=300)  # cache for 5 minutes so repeated searches are fast
def fetch_news(keyword: str, country: str = "IN", lang: str = "en", num_results: int = 10):
    encoded_keyword = quote(keyword)
    rss_url = (
        f"https://news.google.com/rss/search?q={encoded_keyword}"
        f"&hl={lang}-{country}&gl={country}&ceid={country}:{lang}"
    )
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(rss_url, headers=headers, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, features="xml")
    items = soup.find_all("item")

    news_list = []
    for item in items[:num_results]:
        title = item.title.text if item.title else "No title"
        link = item.link.text if item.link else ""
        pub_date = item.pubDate.text if item.pubDate else ""
        source = item.source.text if item.source else ""
        news_list.append(
            {"title": title, "link": link, "pub_date": pub_date, "source": source}
        )
    return news_list


def build_docx(keyword: str, news_list: list) -> BytesIO:
    doc = Document()
    doc.add_heading(f"News results for: {keyword}", 0)
    for news in news_list:
        doc.add_paragraph(news["title"], style="List Bullet")
        doc.add_paragraph(news["link"])
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


# --- UI ---
with st.form("search_form"):
    keyword = st.text_input("Enter a keyword", placeholder="e.g. AI")
    col1, col2 = st.columns(2)
    with col1:
        num_results = st.slider("Number of results", 5, 20, 10)
    with col2:
        country = st.selectbox("Country", ["IN", "US", "GB"], index=0)
    submitted = st.form_submit_button("Search", use_container_width=True)

if submitted:
    if not keyword.strip():
        st.warning("Please enter a keyword first.")
    else:
        with st.spinner(f"Fetching news for '{keyword}'..."):
            try:
                news_list = fetch_news(keyword.strip(), country=country, num_results=num_results)
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                news_list = []

        if news_list:
            st.success(f"Found {len(news_list)} articles for '{keyword}'")
            for i, news in enumerate(news_list, start=1):
                st.markdown(f"**{i}. [{news['title']}]({news['link']})**")
                meta = " · ".join(filter(None, [news["source"], news["pub_date"]]))
                if meta:
                    st.caption(meta)

            docx_buffer = build_docx(keyword, news_list)
            st.download_button(
                label="⬇️ Download as Word (.docx)",
                data=docx_buffer,
                file_name=f"news_{keyword.strip().replace(' ', '_')}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        else:
            st.info("No articles found. Try a different keyword.")

st.divider()
st.caption("Data source: Google News RSS. Built with Streamlit.")
