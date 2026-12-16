import os
import streamlit as st
import pandas as pd
import mysql.connector
from mysql.connector import Error

st.set_page_config(page_title="Battle_Tracker Project App", page_icon="⚔️", layout="wide")

st.title("⚔️ Battle_Tracker")
st.write("Add a terrain record to the database and search armies by faction.")

# Put your MySQL settings in .streamlit/secrets.toml, or use environment variables.
# secrets.toml example:
# [mysql]
# host = "localhost"
# port = 3306
# user = "root"
# password = "your_mysql_password"
# database = "Battle_Tracker"


def connect_db():
    """Connect to the Battle_Tracker MySQL database."""
    try:
        if "mysql" in st.secrets:
            settings = dict(st.secrets["mysql"])
        else:
            settings = {
                "host": os.getenv("MYSQL_HOST", "localhost"),
                "port": int(os.getenv("MYSQL_PORT", "3306")),
                "user": os.getenv("MYSQL_USER", "root"),
                "password": os.getenv("MYSQL_PASSWORD", ""),
                "database": os.getenv("MYSQL_DATABASE", "Battle_Tracker"),
            }
        return mysql.connector.connect(**settings)
    except Exception as error:
        st.error(f"Could not connect to MySQL: {error}")
        return None


def get_terrain():
    """Return all terrain rows so the app can display the table."""
    connection = connect_db()
    if connection is None:
        return pd.DataFrame()

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT Terrain_ID, Terrain_Name, Terrain_Description
            FROM terrain
            ORDER BY Terrain_ID
        """)
        return pd.DataFrame(cursor.fetchall())
    except Error as error:
        st.error(f"Could not load terrain: {error}")
        return pd.DataFrame()
    finally:
        if cursor:
            cursor.close()
        connection.close()


def add_terrain(name, description):
    """Insert one terrain row. Terrain_ID is not AUTO_INCREMENT in this schema."""
    connection = connect_db()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        # Get the next ID because Terrain_ID is not AUTO_INCREMENT.
        cursor.execute("SELECT COALESCE(MAX(Terrain_ID), 0) + 1 FROM terrain")
        new_id = cursor.fetchone()[0]

        cursor.execute(
            """
            INSERT INTO terrain (Terrain_ID, Terrain_Name, Terrain_Description)
            VALUES (%s, %s, %s)
            """,
            (new_id, name, description),
        )
        connection.commit()
        st.session_state["last_inserted_terrain"] = new_id
        return True
    except Error as error:
        connection.rollback()
        st.error(f"Insert failed: {error}")
        return False
    finally:
        if cursor:
            cursor.close()
        connection.close()


def search_armies_by_faction(faction_text):
    """Run the faction/army/player join query using a parameterized WHERE filter."""
    connection = connect_db()
    if connection is None:
        return pd.DataFrame()

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        sql = """
            SELECT
                a.Army_ID,
                p.Player_name,
                f.Faction_Name
            FROM armies AS a
            INNER JOIN Players AS p
                ON a.Player_ID = p.Player_ID
            INNER JOIN factions AS f
                ON a.Faction_ID = f.Faction_ID
            WHERE f.Faction_Name LIKE %s
            ORDER BY p.Player_name
        """
        # The text entered in Streamlit fills the WHERE condition.
        cursor.execute(sql, (f"%{faction_text}%",))
        return pd.DataFrame(cursor.fetchall())
    except Error as error:
        st.error(f"Search failed: {error}")
        return pd.DataFrame()
    finally:
        if cursor:
            cursor.close()
        connection.close()


# ------------------------ Part 1: INSERT with button ------------------------

st.header("1. Add a terrain record")
st.write(
    "Enter a terrain name and description, then click the button. "
    "The app inserts one row into the `terrain` table and displays the table below."
)

with st.form("insert_terrain_form"):
    terrain_name = st.text_input("Terrain name", placeholder="Example: Frozen Wasteland")
    terrain_description = st.text_area(
        "Terrain description",
        placeholder="Describe the battlefield terrain...",
    )
    insert_clicked = st.form_submit_button("Insert terrain")

if insert_clicked:
    if not terrain_name.strip():
        st.warning("Please enter a terrain name.")
    elif not terrain_description.strip():
        st.warning("Please enter a terrain description.")
    else:
        if add_terrain(terrain_name.strip(), terrain_description.strip()):
            st.success(
                f"Terrain record inserted successfully! New Terrain_ID: "
                f"{st.session_state['last_inserted_terrain']}"
            )
            st.rerun()

st.subheader("Terrain table contents")
terrain_table = get_terrain()
if terrain_table.empty:
    st.info("No terrain records were found, or the table could not be loaded.")
else:
    st.dataframe(terrain_table, use_container_width=True, hide_index=True)

# ------------------------ Part 2: Query with WHERE input ------------------------

st.divider()
st.header("2. Run a query with a WHERE condition")
st.write(
    "This query lists armies, their players, and their factions. "
    "Type all or part of a faction name; the text is used in the SQL WHERE clause."
)

with st.form("faction_search_form"):
    faction_search = st.text_input(
        "Faction name to search for",
        placeholder="Example: Alien Hives",
    )
    search_clicked = st.form_submit_button("Run faction query")

if search_clicked:
    if not faction_search.strip():
        st.warning("Enter a faction name before running the query.")
    else:
        st.session_state["faction_query_results"] = search_armies_by_faction(
            faction_search.strip()
        )
        st.session_state["faction_query_text"] = faction_search.strip()

if "faction_query_results" in st.session_state:
    st.subheader(
        f"Query results for: {st.session_state.get('faction_query_text', '')}"
    )
    results = st.session_state["faction_query_results"]
    if results.empty:
        st.info("No armies matched that faction name.")
    else:
        st.dataframe(results, use_container_width=True, hide_index=True)

    st.caption("SQL used:")
    st.code(
        """
SELECT
    a.Army_ID,
    p.Player_name,
    f.Faction_Name
FROM armies AS a
INNER JOIN Players AS p
    ON a.Player_ID = p.Player_ID
INNER JOIN factions AS f
    ON a.Faction_ID = f.Faction_ID
WHERE f.Faction_Name LIKE '%your text%'
ORDER BY p.Player_name;
        """.strip(),
        language="sql",
    )

st.sidebar.header("Database connection")
st.sidebar.write("Schema: `Battle_Tracker`")
st.sidebar.caption(
    "Make sure MySQL is running and your connection settings are correct."
)
