import csv
import io
import streamlit as st
from pymongo import MongoClient

# Page setup
st.set_page_config(
    page_title="Event Manager",
    page_icon="📅",
    layout="wide"
)

# Subtle custom CSS for a modern dashboard look
st.markdown("""
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
        padding: 1.8rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .hero-banner h1 {
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    .hero-banner p {
        margin: 0.4rem 0 0 0;
        opacity: 0.9;
        font-size: 1rem;
    }
    </style>
""", unsafe_allow_html=True)

# Connect to MongoDB Atlas
@st.cache_resource
def get_db():
    MONGO_URI = st.secrets["MONGO_URI"]
    client = MongoClient(MONGO_URI)
    return client["event_manager_db"]

db = get_db()
events_col = db["events"]
registrations_col = db["registrations"]

# Hero Header
st.markdown("""
    <div class="hero-banner">
        <h1>Event & Registration Manager</h1>
        <p>Create events, manage student registrations, track attendance, and export rosters.</p>
    </div>
""", unsafe_allow_html=True)

# Top KPI Metric Cards
total_events = events_col.count_documents({})
total_regs = registrations_col.count_documents({})
total_attended = registrations_col.count_documents({"attended": True})
att_rate = f"{(total_attended / total_regs * 100):.0f}%" if total_regs > 0 else "0%"

m1, m2, m3 = st.columns(3)
with m1:
    with st.container(border=True):
        st.metric("Total Events", total_events)
with m2:
    with st.container(border=True):
        st.metric("Total Registrations", total_regs)
with m3:
    with st.container(border=True):
        st.metric("Attendance Rate", att_rate)

st.write("")

# 4 Clean Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 View Events",
    "➕ Create Event",
    "🎓 Register Student",
    "✅ Attendance & Export"
])

# --- TAB 1: VIEW EVENTS ---
with tab1:
    st.subheader("All Events")
    events = list(events_col.find({}, {"_id": 0}))
    if not events:
        st.info("No events yet. Head to the **Create Event** tab to add your first one.")
    else:
        table_data = []
        for e in events:
            reg_count = registrations_col.count_documents({"event_id": e["event_id"]})
            fill_pct = min(int((reg_count / e["max_capacity"]) * 100), 100) if e["max_capacity"] > 0 else 0
            table_data.append({
                "Event ID": e["event_id"],
                "Title": e["title"],
                "Date": e["date"],
                "Venue": e["venue"],
                "Registered": f"{reg_count} / {e['max_capacity']}",
                "Capacity Filled": fill_pct
            })

        st.dataframe(
            table_data,
            width="stretch",
            hide_index=True,
            column_config={
                "Capacity Filled": st.column_config.ProgressColumn(
                    "Capacity Filled",
                    format="%d%%",
                    min_value=0,
                    max_value=100,
                )
            }
        )

# --- TAB 2: CREATE EVENT ---
with tab2:
    st.subheader("Create a New Event")
    with st.container(border=True):
        with st.form("create_event_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                title = st.text_input("Event Title", placeholder="e.g., Python & DSA Workshop")
                venue = st.text_input("Venue", placeholder="e.g., Main Auditorium")
            with c2:
                date = st.date_input("Event Date")
                capacity = st.number_input("Max Capacity", min_value=1, value=50, step=1)

            submitted = st.form_submit_button("Create Event", type="primary")

            if submitted:
                if not title.strip() or not venue.strip():
                    st.error("Please fill in both Event Title and Venue.")
                else:
                    event_count = events_col.count_documents({})
                    event_id = f"EVT{event_count + 1:03d}"
                    events_col.insert_one({
                        "event_id": event_id,
                        "title": title.strip(),
                        "date": str(date),
                        "venue": venue.strip(),
                        "max_capacity": int(capacity)
                    })
                    st.success(f"Event created! Event ID: **{event_id}**")
                    st.rerun()

# --- TAB 3: REGISTER STUDENT ---
with tab3:
    st.subheader("Register a Student")
    events = list(events_col.find({}, {"_id": 0}))
    if not events:
        st.warning("Create an event first before registering students.")
    else:
        with st.container(border=True):
            event_options = {f"{e['event_id']} — {e['title']}": e for e in events}
            selected_label = st.selectbox("Select Event", list(event_options.keys()))
            selected_event = event_options[selected_label]

            with st.form("register_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                with c1:
                    name = st.text_input("Student Name", placeholder="Full Name")
                with c2:
                    roll_no = st.text_input("Roll Number", placeholder="e.g., 21CS045")
                with c3:
                    dept = st.text_input("Department", placeholder="e.g., CSE")

                reg_submitted = st.form_submit_button("Register Student", type="primary")

                if reg_submitted:
                    event_id = selected_event["event_id"]
                    reg_count = registrations_col.count_documents({"event_id": event_id})

                    if not name.strip() or not roll_no.strip() or not dept.strip():
                        st.error("Please fill in all fields.")
                    elif reg_count >= selected_event["max_capacity"]:
                        st.error("Sorry, this event is already full.")
                    elif registrations_col.find_one({"event_id": event_id, "roll_no": roll_no.strip().upper()}):
                        st.warning("This student is already registered for this event.")
                    else:
                        registrations_col.insert_one({
                            "event_id": event_id,
                            "student_name": name.strip(),
                            "roll_no": roll_no.strip().upper(),
                            "department": dept.strip().upper(),
                            "attended": False
                        })
                        st.success(f"**{name.strip()}** registered for **{selected_event['title']}**!")
                        st.rerun()

# --- TAB 4: ATTENDANCE, UNREGISTER & EXPORT ---
with tab4:
    st.subheader("Manage Registrations & Export CSV")
    events = list(events_col.find({}, {"_id": 0}))
    if not events:
        st.info("No events available yet.")
    else:
        event_options = {f"{e['event_id']} — {e['title']}": e["event_id"] for e in events}
        chosen_label = st.selectbox("Choose Event", list(event_options.keys()), key="att_event")
        chosen_id = event_options[chosen_label]

        records = list(registrations_col.find({"event_id": chosen_id}, {"_id": 0}))
        if not records:
            st.info("No students registered for this event yet.")
        else:
            st.dataframe(records, width="stretch", hide_index=True)

            with st.container(border=True):
                roll_list = [r["roll_no"] for r in records]
                selected_roll = st.selectbox("Select Student Roll Number", roll_list)

                col1, col2, col3 = st.columns([1, 1, 2])
                with col1:
                    if st.button("Mark Present", type="primary", use_container_width=True):
                        registrations_col.update_one(
                            {"event_id": chosen_id, "roll_no": selected_roll},
                            {"$set": {"attended": True}}
                        )
                        st.rerun()
                with col2:
                    if st.button("Unregister Student", use_container_width=True):
                        registrations_col.delete_one(
                            {"event_id": chosen_id, "roll_no": selected_roll}
                        )
                        st.rerun()
                with col3:
                    output = io.StringIO()
                    writer = csv.writer(output)
                    writer.writerow(["Event ID", "Student Name", "Roll Number", "Department", "Attended"])
                    for r in records:
                        writer.writerow([
                            r["event_id"],
                            r["student_name"],
                            r["roll_no"],
                            r["department"],
                            "Yes" if r["attended"] else "No"
                        ])
                    st.download_button(
                        label="⬇️ Download Participant List (CSV)",
                        data=output.getvalue(),
                        file_name=f"{chosen_id}_participants.csv",
                        mime="text/csv",
                        use_container_width=True
                    )