import streamlit as st
import pandas as pd
import backend

# --- Session State Management ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'user_name' not in st.session_state:
    st.session_state.user_name = None

def login():
    """Handles user login."""
    st.title("Fitness Tracker - Login")
    email = st.text_input("Enter your email:")
    if st.button("Login"):
        user = backend.get_user_by_email(email)
        if user:
            st.session_state.logged_in = True
            st.session_state.user_id = user[0]
            st.session_state.user_name = user[1]
            st.success(f"Welcome back, {user[1]}!")
            st.rerun()
        else:
            st.error("User not found. Please register.")
            
def register():
    """Handles user registration."""
    st.title("Fitness Tracker - Register")
    with st.form("register_form"):
        name = st.text_input("Name")
        email = st.text_input("Email")
        weight = st.number_input("Current Weight (kg)", min_value=1.0)
        submitted = st.form_submit_button("Register")
        if submitted:
            user_id = backend.create_user(name, email, weight)
            if user_id:
                st.success("Registration successful! Please log in.")
            else:
                st.error("User with this email already exists.")

# --- Main App Sections ---

def show_profile_management():
    """Displays the user profile management section."""
    st.header("👤 User Profile")
    if st.session_state.user_id:
        user_data = backend.get_user_by_email(st.text_input("Your Email", value=st.session_state.user_name, disabled=True))
        if user_data:
            with st.form("update_profile"):
                name = st.text_input("Name", value=user_data[1])
                weight = st.number_input("Weight (kg)", value=float(user_data[3]))
                if st.form_submit_button("Update Profile"):
                    backend.update_user_profile(user_data[0], name, user_data[2], weight)
                    st.success("Profile updated successfully!")

def show_workout_tracking():
    """Displays the workout logging and history section."""
    st.header("🏋️ Workout & Progress Tracking")
    
    # Log New Workout
    st.subheader("Log a New Workout")
    with st.form("new_workout_form"):
        date = st.date_input("Date")
        duration = st.number_input("Duration (minutes)", min_value=1)
        
        st.write("Exercises:")
        num_exercises = st.number_input("Number of exercises", min_value=1, value=1)
        exercises = []
        for i in range(num_exercises):
            st.write(f"--- Exercise {i+1} ---")
            name = st.text_input(f"Exercise Name {i+1}")
            reps = st.number_input(f"Reps {i+1}", min_value=0)
            sets = st.number_input(f"Sets {i+1}", min_value=0)
            weight = st.number_input(f"Weight Lifted (kg) {i+1}", min_value=0.0)
            exercises.append({'name': name, 'reps': reps, 'sets': sets, 'weight': weight})
        
        if st.form_submit_button("Log Workout"):
            backend.create_workout(st.session_state.user_id, date, duration, exercises)
            st.success("Workout logged successfully!")

    # View Workout History
    st.subheader("Workout History")
    workouts = backend.get_user_workouts(st.session_state.user_id)
    if workouts:
        df = pd.DataFrame(workouts, columns=['ID', 'User ID', 'Date', 'Duration'])
        st.dataframe(df)
        st.line_chart(df[['Date', 'Duration']].set_index('Date'))
    else:
        st.info("No workouts logged yet.")

def show_social_leaderboard():
    """Displays the social and leaderboard sections."""
    st.header("🤝 Social & Leaderboard")
    
    # Friend Management
    st.subheader("Add/Remove Friends")
    col1, col2 = st.columns(2)
    with col1:
        friend_email = st.text_input("Friend's Email to add:")
        if st.button("Add Friend"):
            if backend.add_friend(st.session_state.user_id, friend_email):
                st.success("Friend added!")
            else:
                st.error("Could not add friend. User not found or already added.")
    with col2:
        friends = backend.get_friends(st.session_state.user_id)
        if friends:
            friend_names = [f[1] for f in friends]
            selected_friend_name = st.selectbox("Select a friend to remove:", friend_names)
            if st.button("Remove Friend"):
                friend_to_remove = next((f for f in friends if f[1] == selected_friend_name), None)
                if friend_to_remove:
                    backend.remove_friend(st.session_state.user_id, friend_to_remove[0])
                    st.success("Friend removed!")
    
    # Leaderboard
    st.subheader("Weekly Leaderboard")
    leaderboard_data = backend.get_weekly_leaderboard(st.session_state.user_id)
    if leaderboard_data:
        df_leaderboard = pd.DataFrame(leaderboard_data, columns=['Name', 'Total Minutes'])
        st.dataframe(df_leaderboard.set_index('Name'))
    else:
        st.info("No friends or friend workouts this week.")
        
def show_goal_setting():
    """Displays the goal setting section."""
    st.header("🎯 Goal Setting")
    
    st.subheader("Set a New Goal")
    with st.form("new_goal_form"):
        goal_description = st.text_input("Goal Description (e.g., 'Workout 5 times a week')")
        target_value = st.number_input("Target Value", min_value=1)
        if st.form_submit_button("Set Goal"):
            backend.create_goal(st.session_state.user_id, goal_description, target_value)
            st.success("Goal set successfully!")
    
    st.subheader("Your Goals")
    goals = backend.get_goals(st.session_state.user_id)
    if goals:
        for goal in goals:
            st.write(f"**{goal[2]}**")
            current_value = st.number_input("Current Progress", value=goal[4], key=f"goal_progress_{goal[0]}")
            st.progress(min(1.0, current_value / goal[3]))
            if st.button("Update Progress", key=f"update_btn_{goal[0]}"):
                backend.update_goal_progress(goal[0], current_value)
                st.success("Progress updated!")
    else:
        st.info("No goals set yet.")

def show_business_insights():
    """Displays the business insights section."""
    st.header("📊 Business Insights")
    insights = backend.get_business_insights(st.session_state.user_id)
    
    if insights['total_workouts'] is not None:
        st.metric(label="Total Workouts Logged", value=insights['total_workouts'])
    if insights['total_duration'] is not None:
        st.metric(label="Total Duration of All Workouts", value=f"{insights['total_duration']} minutes")
    if insights['avg_duration'] is not None:
        st.metric(label="Average Workout Duration", value=f"{insights['avg_duration']:.2f} minutes")
    if insights['max_reps'] is not None:
        st.metric(label="Max Reps in a Single Exercise", value=insights['max_reps'])
    if insights['min_weight_lifted'] is not None:
        st.metric(label="Min Weight Lifted in an Exercise", value=f"{insights['min_weight_lifted']} kg")
    
    if insights['total_workouts'] is None:
        st.info("Log some workouts to see your insights!")

# --- Main App Logic ---

def main_app():
    """The main application interface after a user is logged in."""
    st.sidebar.title(f"Hello, {st.session_state.user_name}!")
    st.sidebar.button("Logout", on_click=lambda: st.session_state.update(logged_in=False, user_id=None, user_name=None))

    page = st.sidebar.radio("Navigation", ["Profile", "Workout & Progress", "Social & Leaderboard", "Goal Setting", "Business Insights"])

    if page == "Profile":
        show_profile_management()
    elif page == "Workout & Progress":
        show_workout_tracking()
    elif page == "Social & Leaderboard":
        show_social_leaderboard()
    elif page == "Goal Setting":
        show_goal_setting()
    elif page == "Business Insights":
        show_business_insights()

if st.session_state.logged_in:
    main_app()
else:
    st.sidebar.title("Login/Register")
    page = st.sidebar.radio("Choose an option:", ["Login", "Register"])
    if page == "Login":
        login()
    else:
        register()