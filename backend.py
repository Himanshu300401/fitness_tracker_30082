import psycopg2

# Database connection details
DB_NAME = "fitness_tracker"
DB_USER = "postgres"
DB_PASSWORD = "1234"
DB_HOST = "localhost"
DB_PORT = "5432"

def get_db_connection():
    """Establishes and returns a new database connection."""
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    return conn

# --- User Profile CRUD ---

def create_user(name, email, weight):
    """Creates a new user profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (name, email, weight) VALUES (%s, %s, %s) RETURNING user_id;", (name, email, weight))
        user_id = cursor.fetchone()[0]
        conn.commit()
        return user_id
    except psycopg2.IntegrityError:
        return None  # Email already exists
    finally:
        cursor.close()
        conn.close()

def get_user_by_email(email):
    """Retrieves a user's profile by email."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = %s;", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def update_user_profile(user_id, name, email, weight):
    """Updates an existing user's profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET name = %s, email = %s, weight = %s WHERE user_id = %s;", (name, email, weight, user_id))
    conn.commit()
    cursor.close()
    conn.close()

# --- Workout and Progress Tracking CRUD ---

def create_workout(user_id, date, duration, exercises):
    """Logs a new workout and its exercises."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO workouts (user_id, workout_date, duration_minutes) VALUES (%s, %s, %s) RETURNING workout_id;", (user_id, date, duration))
        workout_id = cursor.fetchone()[0]

        for ex in exercises:
            cursor.execute(
                "INSERT INTO exercises (workout_id, exercise_name, reps, sets, weight_lifted) VALUES (%s, %s, %s, %s, %s);",
                (workout_id, ex['name'], ex['reps'], ex['sets'], ex['weight'])
            )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def get_user_workouts(user_id):
    """Retrieves all workouts for a specific user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM workouts WHERE user_id = %s ORDER BY workout_date DESC;", (user_id,))
    workouts = cursor.fetchall()
    cursor.close()
    conn.close()
    return workouts

# --- Leaderboard and Social Connections ---

def add_friend(user_id, friend_email):
    """Adds a new friend connection."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT user_id FROM users WHERE email = %s;", (friend_email,))
        friend_id = cursor.fetchone()[0]
        cursor.execute("INSERT INTO friends (user_id, friend_id) VALUES (%s, %s);", (user_id, friend_id))
        conn.commit()
        return True
    except (psycopg2.Error, TypeError):
        return False  # Friend not found or already exists
    finally:
        cursor.close()
        conn.close()

def remove_friend(user_id, friend_id):
    """Removes a friend connection."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM friends WHERE user_id = %s AND friend_id = %s;", (user_id, friend_id))
    conn.commit()
    cursor.close()
    conn.close()

def get_friends(user_id):
    """Retrieves a list of friends for a user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.user_id, u.name, u.email
        FROM users u
        JOIN friends f ON u.user_id = f.friend_id
        WHERE f.user_id = %s;
    """, (user_id,))
    friends = cursor.fetchall()
    cursor.close()
    conn.close()
    return friends

def get_weekly_leaderboard(user_id):
    """Generates a leaderboard of friends based on weekly workout minutes."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.name, SUM(w.duration_minutes) AS total_minutes
        FROM users u
        JOIN workouts w ON u.user_id = w.user_id
        WHERE u.user_id IN (
            SELECT friend_id FROM friends WHERE user_id = %s
        )
        AND w.workout_date >= date_trunc('week', NOW())
        GROUP BY u.name
        ORDER BY total_minutes DESC;
    """, (user_id,))
    leaderboard = cursor.fetchall()
    cursor.close()
    conn.close()
    return leaderboard

# --- Goal Setting ---

def create_goal(user_id, description, target_value):
    """Sets a new fitness goal."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO goals (user_id, goal_description, target_value) VALUES (%s, %s, %s);", (user_id, description, target_value))
    conn.commit()
    cursor.close()
    conn.close()

def get_goals(user_id):
    """Retrieves a user's goals."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM goals WHERE user_id = %s;", (user_id,))
    goals = cursor.fetchall()
    cursor.close()
    conn.close()
    return goals

def update_goal_progress(goal_id, new_value):
    """Updates the current progress of a goal."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE goals SET current_value = %s WHERE goal_id = %s;", (new_value, goal_id))
    conn.commit()
    cursor.close()
    conn.close()

# --- Business Insights ---

def get_business_insights(user_id):
    """Provides a set of business insights for a user's data."""
    conn = get_db_connection()
    cursor = conn.cursor()
    insights = {}
    
    # Total workouts
    cursor.execute("SELECT COUNT(*) FROM workouts WHERE user_id = %s;", (user_id,))
    insights['total_workouts'] = cursor.fetchone()[0]

    # Total duration
    cursor.execute("SELECT SUM(duration_minutes) FROM workouts WHERE user_id = %s;", (user_id,))
    insights['total_duration'] = cursor.fetchone()[0]

    # Average workout duration
    cursor.execute("SELECT AVG(duration_minutes) FROM workouts WHERE user_id = %s;", (user_id,))
    insights['avg_duration'] = cursor.fetchone()[0]

    # Max reps
    cursor.execute("SELECT MAX(reps) FROM exercises e JOIN workouts w ON e.workout_id = w.workout_id WHERE w.user_id = %s;", (user_id,))
    insights['max_reps'] = cursor.fetchone()[0]

    # Min weight lifted
    cursor.execute("SELECT MIN(weight_lifted) FROM exercises e JOIN workouts w ON e.workout_id = w.workout_id WHERE w.user_id = %s;", (user_id,))
    insights['min_weight_lifted'] = cursor.fetchone()[0]

    cursor.close()
    conn.close()
    return insights