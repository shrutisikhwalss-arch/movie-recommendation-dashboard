import streamlit as st
import pandas as pd
import plotly.express as px

st.title("IMDb Top 1000 Movie Recommendation Dashboard")

@st.cache_data
def load_data():
    df = pd.read_csv("imdb_top_1000.csv")
    # Strip any accidental whitespace from column names & string values
    df.columns = df.columns.str.strip()
    df["Movie"] = df["Movie"].str.strip()
    df["Genre"] = df["Genre"].str.strip()
    # Build a list of individual genres per movie
    df["Genre_List"] = df["Genre"].apply(
        lambda g: [x.strip() for x in g.split(",")]
    )
    # Collect all unique individual genres for the filter
    all_genres = sorted(
        set(g for genres in df["Genre_List"] for g in genres)
    )
    return df, all_genres

df, all_genres = load_data()

with st.sidebar:
    st.header("🔍 Filter Movies")

    genre_filter = st.multiselect(
        "Filter by Genre",
        options=all_genres,
        default=[],
        placeholder="All genres",
    )

    min_rating, max_rating = float(df["Rating"].min()), float(df["Rating"].max())
    rating_range = st.slider(
        "Minimum Rating",
        min_value=min_rating,
        max_value=max_rating,
        value=min_rating,
        step=0.1,
    )

    sort_order = st.radio(
        "Sort Movies By",
        ["Rating ↓ (Best first)", "Rating ↑ (Lowest first)", "Title A→Z"],
    )

filtered_df = df[df["Rating"] >= rating_range].copy()

if genre_filter:
    # Keep movies that contain at least one of the selected genres
    mask = filtered_df["Genre_List"].apply(
        lambda gl: bool(set(gl) & set(genre_filter))
    )
    filtered_df = filtered_df[mask]

if sort_order == "Rating ↓ (Best first)":
    filtered_df = filtered_df.sort_values("Rating", ascending=False)
elif sort_order == "Rating ↑ (Lowest first)":
    filtered_df = filtered_df.sort_values("Rating", ascending=True)
else:
    filtered_df = filtered_df.sort_values("Movie")

col1, col2, col3 = st.columns(3)
col1.metric("Movies in view", len(filtered_df))
col2.metric("Avg Rating", f"{filtered_df['Rating'].mean():.2f}" if not filtered_df.empty else "–")
col3.metric("Top Rating", f"{filtered_df['Rating'].max():.1f}" if not filtered_df.empty else "–")

st.divider()

movie_options = sorted(df["Movie"].tolist())
selected_movie = st.selectbox("Choose a Movie", options=movie_options)

if selected_movie:
    row = df[df["Movie"] == selected_movie].iloc[0]
    selected_genres = set(row["Genre_List"])

    # Score every other movie by how many genres it shares
    others = df[df["Movie"] != selected_movie].copy()
    others["shared_genres"] = others["Genre_List"].apply(
        lambda gl: len(set(gl) & selected_genres)
    )
    recommendations = (
        others[others["shared_genres"] > 0]
        .sort_values(["shared_genres", "Rating"], ascending=[False, False])
        .head(10)
        .reset_index(drop=True)
    )

    st.write(
        f"**{selected_movie}** → Genres: `{row['Genre']}` |  {row['Rating']}"
    )

    if recommendations.empty:
        st.warning("No similar movies found in the dataset.")
    else:
        st.write(f"Top **{len(recommendations)}** movies with overlapping genres:")
        display_cols = ["Movie", "Genre", "Rating", "shared_genres"]
        rec_display = recommendations[display_cols].rename(
            columns={"shared_genres": "Genres in Common"}
        )
        rec_display.index = rec_display.index + 1          # 1-based index
        st.dataframe(rec_display, use_container_width=True)

st.divider()

# ── Filtered Dataset Table ────────────────────────────────────────────────────
st.subheader("Movie Dataset")

if filtered_df.empty:
    st.warning("No movies match the current filters.")
else:
    display_df = filtered_df[["Movie", "Genre", "Rating"]].reset_index(drop=True)
    display_df.index = display_df.index + 1
    st.dataframe(display_df, use_container_width=True, height=350)

st.divider()

# ── Charts ────────────────────────────────────────────────────────────────────
st.subheader("Visualisations")

tab1, tab2 = st.tabs(["Top 20 by Rating", "Genre Distribution"])

with tab1:
    top20 = filtered_df.sort_values("Rating", ascending=False).head(20)
    if top20.empty:
        st.info("No data to display with current filters.")
    else:
        fig_bar = px.bar(
            top20,
            x="Rating",
            y="Movie",
            color="Rating",
            orientation="h",
            color_continuous_scale="Viridis",
            title="Top 20 Movies by Rating",
            labels={"Rating": "IMDb Rating", "Movie": ""},
        )
        fig_bar.update_layout(
            yaxis={"categoryorder": "total ascending"},
            coloraxis_showscale=False,
            height=600,
            margin=dict(l=10, r=10),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

with tab2:
    # Explode multi-genre entries so each genre gets its own count row
    genre_counts = (
        filtered_df["Genre_List"]
        .explode()
        .value_counts()
        .reset_index()
    )
    genre_counts.columns = ["Genre", "Count"]

    if genre_counts.empty:
        st.info("No data to display with current filters.")
    else:
        fig_pie = px.pie(
            genre_counts,
            names="Genre",
            values="Count",
            title="Genre Distribution in Filtered Movies",
            hole=0.35,
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_pie, use_container_width=True)