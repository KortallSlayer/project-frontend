import streamlit as st
import mysql.connector

st.set_page_config(page_title="BattleTracker Front End", layout="centered")
st.title("⚔️ BattleTracker Front End")
st.caption("Search army data, add terrain, and see the changed list.")

with st.sidebar:
    st.header("Connection")
    host = st.text_input("Host", "127.0.0.1")
    port = st.number_input("Port", 1, 65535, 3306)
    user = st.text_input("MySQL username", "root")
    password = st.text_input("MySQL password", type="password")
    st.caption("Use the password from your MySQL installation.")


def connect():
    return mysql.connector.connect(
        host=host, port=int(port), user=user, password=password,
        database="BattleTracker"
    )


def select_rows(sql, parameters=()):
    connection = connect()
    cursor = connection.cursor(dictionary=True)
    cursor.execute(sql, parameters)
    rows = cursor.fetchall()
    cursor.close()
    connection.close()
    return rows


def change_data(sql, parameters=()):
    connection = connect()
    cursor = connection.cursor()
    cursor.execute(sql, parameters)
    connection.commit()
    cursor.close()
    connection.close()


if st.sidebar.button("Test connection"):
    try:
        connection = connect()
        connection.close()
        st.sidebar.success("Connected to the BattleTracker database.")
    except mysql.connector.Error as error:
        st.sidebar.error(f"Could not connect: {error}")


st.subheader("1. Find armies by faction")
st.write("Search for armies belonging to a faction.")
faction_name = st.text_input("Faction name contains")

if st.button("Show armies"):
    try:
        rows = select_rows(
            """
            SELECT
                a.Army_ID AS army,
                p.Player_name AS player,
                f.Faction_Name AS faction
            FROM armies AS a
            JOIN Players AS p ON p.Player_ID = a.Player_ID
            JOIN factions AS f ON f.Faction_ID = a.Faction_ID
            WHERE f.Faction_Name LIKE %s
            ORDER BY p.Player_name, a.Army_ID;
            """,
            (f"%{faction_name.strip()}%",),
        )
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("No matching armies were found.")
    except mysql.connector.Error as error:
        st.error(f"Could not load armies: {error}")


st.divider()
st.subheader("2. Add terrain")
st.write("Add a new terrain type to the BattleTracker database.")

with st.form("new_terrain"):
    terrain_name = st.text_input("New terrain name")
    terrain_description = st.text_area("Terrain description")
    add_terrain = st.form_submit_button("Add terrain")

if add_terrain:
    clean_name = terrain_name.strip()
    clean_description = terrain_description.strip()

    if not clean_name:
        st.warning("Type a terrain name before selecting Add terrain.")
    elif not clean_description:
        st.warning("Enter a description for the terrain.")
    else:
        try:
            exists = select_rows(
                """
                SELECT 1 FROM terrain
                WHERE LOWER(Terrain_Name) = LOWER(%s)
                LIMIT 1;
                """,
                (clean_name,),
            )
            if exists:
                st.info("That terrain is already in the database.")
            else:
                # Terrain_ID is not AUTO_INCREMENT in the supplied schema.
                connection = connect()
                cursor = connection.cursor()
                cursor.execute(
                    "SELECT COALESCE(MAX(Terrain_ID), 0) + 1 FROM terrain;"
                )
                new_terrain_id = cursor.fetchone()[0]
                cursor.execute(
                    """
                    INSERT INTO terrain
                        (Terrain_ID, Terrain_Name, Terrain_Description)
                    VALUES (%s, %s, %s);
                    """,
                    (new_terrain_id, clean_name, clean_description),
                )
                connection.commit()
                cursor.close()
                connection.close()
                st.success(f"Added terrain: {clean_name}")
        except mysql.connector.Error as error:
            st.error(f"Could not add the terrain: {error}")


if st.button("Show terrain"):
    try:
        rows = select_rows(
            """
            SELECT Terrain_ID, Terrain_Name, Terrain_Description
            FROM terrain
            ORDER BY Terrain_Name;
            """
        )
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("There are no terrain records in the database.")
    except mysql.connector.Error as error:
        st.error(f"Could not load terrain: {error}")


st.caption("BattleTracker — focus on the database action and its result.")
