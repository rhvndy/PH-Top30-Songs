import requests
import streamlit as st

CHART_URL = "https://rss.marketingtools.apple.com/api/v2/ph/music/most-played/50/songs.json"
TOP_SONG_COUNT = 30


class ChartFetchError(Exception):
    pass


def parse_top_songs(payload):
    if not isinstance(payload, dict):
        raise ValueError("Apple Music returned an unexpected chart format.")

    feed = payload.get("feed")
    if not isinstance(feed, dict) or not isinstance(feed.get("results"), list):
        raise ValueError("Apple Music returned an unexpected chart format.")

    songs = []
    for rank, item in enumerate(feed["results"][:TOP_SONG_COUNT], start=1):
        if not isinstance(item, dict):
            raise ValueError("Apple Music returned an unexpected song entry.")
        name = item.get("name")
        artist = item.get("artistName")
        if not isinstance(name, str) or not isinstance(artist, str):
            raise ValueError("Apple Music returned a song without a title or artist.")
        artwork = item.get("artworkUrl100")
        url = item.get("url")
        if isinstance(artwork, str):
            artwork = artwork.replace("100x100bb", "300x300bb")

        songs.append({
            "rank": rank,
            "name": name,
            "artist": artist,
            "artwork": artwork if isinstance(artwork, str) else None,
            "url": url if isinstance(url, str) else None,
        })

    return songs


@st.cache_data(ttl=3600)
def fetch_top_songs():
    try:
        response = requests.get(CHART_URL, timeout=(5, 20))
        response.raise_for_status()
        return parse_top_songs(response.json())
    except (requests.RequestException, ValueError) as exc:
        raise ChartFetchError(
            f"Could not load the Apple Music Philippines chart: {exc}"
        ) from exc


@st.fragment(run_every=3600)
def show_top_songs():
    try:
        songs = fetch_top_songs()
    except ChartFetchError as exc:
        st.error(f"{exc} Please try again later.")
        return

    if not songs:
        st.error("Apple Music returned no chart entries. Please try again later.")
        return

    current_ranks = {
        (song["name"], song["artist"]): song["rank"] for song in songs
    }
    previous_ranks = st.session_state.get("chart_current_ranks")
    if previous_ranks != current_ranks:
        st.session_state["chart_previous_ranks"] = previous_ranks or {}
        st.session_state["chart_current_ranks"] = current_ranks
    previous_ranks = st.session_state.get("chart_previous_ranks", {})

    for start in range(0, len(songs), 3):
        columns = st.columns(3, gap="large")
        for column, song in zip(columns, songs[start:start + 3]):
            with column:
                previous_rank = previous_ranks.get((song["name"], song["artist"]))
                movement = ""
                if previous_rank is not None and song["rank"] < previous_rank:
                    movement = " :green[↑]"
                elif previous_rank is not None and song["rank"] > previous_rank:
                    movement = " :red[↓]"
                st.markdown(f"### #{song['rank']}{movement}")
                if song["artwork"]:
                    st.image(
                        song["artwork"],
                        caption=f"Album art for {song['name']}",
                        width=320,
                    )
                else:
                    st.caption("Album artwork unavailable")
                st.subheader(song["name"])
                st.write(song["artist"])
                if song["url"]:
                    st.link_button("Open in Apple Music", song["url"])


def main():
    st.set_page_config(page_title="Top 30 Philippines Songs", layout="wide")
    st.title("Top 30 Philippines Songs")
    st.caption("Apple Music Philippines · Chart data refreshes automatically every hour.")
    show_top_songs()
    st.divider()
    st.caption("Made by Rhandy Dumo")


if __name__ == "__main__":
    main()
