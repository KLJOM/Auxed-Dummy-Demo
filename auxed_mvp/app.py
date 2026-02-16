from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = "auxed-mvp-secret-key"

# In-memory stores (reset on restart)
users = {}
request_queue = []
request_counter = 1
tokens_purchased = 0

SONGS = [
    {"id": 1, "title": "Blinding Lights - The Weeknd"},
    {"id": 2, "title": "Levitating - Dua Lipa"},
    {"id": 3, "title": "One Dance - Drake"},
    {"id": 4, "title": "As It Was - Harry Styles"},
    {"id": 5, "title": "SICKO MODE - Travis Scott"},
    {"id": 6, "title": "About Damn Time - Lizzo"},
    {"id": 7, "title": "Calm Down - Rema"},
    {"id": 8, "title": "Paint The Town Red - Doja Cat"},
    {"id": 9, "title": "Starboy - The Weeknd"},
    {"id": 10, "title": "Titanium - David Guetta ft. Sia"},
    {"id": 11, "title": "Stay - The Kid LAROI & Justin Bieber"},
    {"id": 12, "title": "Bad Guy - Billie Eilish"},
]


def get_current_username():
    return session.get("username")


def current_user_data():
    username = get_current_username()
    if not username:
        return None
    return users.get(username)


def login_required():
    if "username" not in session:
        flash("Please log in first.", "error")
        return False
    return True


def find_song(song_id):
    return next((song for song in SONGS if song["id"] == song_id), None)


def sorted_queue():
    return sorted(request_queue, key=lambda item: item["tokens_spent"], reverse=True)


@app.context_processor
def inject_nav_context():
    username = get_current_username()
    user = users.get(username) if username else None
    return {
        "current_username": username,
        "current_user_tokens": user["tokens"] if user else None,
    }


@app.route("/")
def index():
    if get_current_username():
        return redirect(url_for("songs"))
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()

        if not username:
            flash("Username is required.", "error")
            return redirect(url_for("login"))

        if username not in users:
            users[username] = {"tokens": 10, "tokens_spent": 0}
            flash(f"Welcome, {username}! You received 10 starter tokens.", "success")
        else:
            flash(f"Welcome back, {username}!", "success")

        session["username"] = username
        return redirect(url_for("songs"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/songs")
def songs():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("songs.html", songs=SONGS)


@app.route("/request/<int:song_id>", methods=["POST"])
def request_song(song_id):
    global request_counter

    if not login_required():
        return redirect(url_for("login"))

    user = current_user_data()
    username = get_current_username()

    song = find_song(song_id)
    if not song:
        flash("Song not found.", "error")
        return redirect(url_for("songs"))

    if user["tokens"] < 1:
        flash("Not enough tokens to request this song.", "error")
        return redirect(url_for("songs"))

    user["tokens"] -= 1
    user["tokens_spent"] += 1

    request_queue.append(
        {
            "id": request_counter,
            "song_id": song["id"],
            "song_title": song["title"],
            "requester": username,
            "tokens_spent": 1,
            "upvoters": [],
        }
    )
    request_counter += 1

    flash(f"Requested '{song['title']}' successfully!", "success")
    return redirect(url_for("queue"))


@app.route("/queue")
def queue():
    if not login_required():
        return redirect(url_for("login"))

    username = get_current_username()
    return render_template("queue.html", queue_items=sorted_queue(), username=username)


@app.route("/upvote/<int:request_id>", methods=["POST"])
def upvote(request_id):
    if not login_required():
        return redirect(url_for("login"))

    username = get_current_username()
    user = current_user_data()

    queue_item = next((item for item in request_queue if item["id"] == request_id), None)
    if not queue_item:
        flash("Request not found.", "error")
        return redirect(url_for("queue"))

    if queue_item["requester"] == username:
        flash("You cannot upvote your own request.", "error")
        return redirect(url_for("queue"))

    if username in queue_item["upvoters"]:
        flash("You already upvoted this request.", "error")
        return redirect(url_for("queue"))

    if user["tokens"] < 1:
        flash("Not enough tokens to upvote.", "error")
        return redirect(url_for("queue"))

    user["tokens"] -= 1
    user["tokens_spent"] += 1
    queue_item["tokens_spent"] += 1
    queue_item["upvoters"].append(username)

    flash(f"You upvoted '{queue_item['song_title']}'.", "success")
    return redirect(url_for("queue"))


@app.route("/buy_tokens", methods=["POST"])
def buy_tokens():
    global tokens_purchased

    if not login_required():
        return redirect(url_for("login"))

    username = get_current_username()
    users[username]["tokens"] += 10
    tokens_purchased += 10

    flash("Purchased 10 tokens successfully.", "success")
    return redirect(request.referrer or url_for("songs"))


@app.route("/dj")
def dj_view():
    return render_template("dj.html", queue_items=sorted_queue())


@app.route("/dj/played/<int:request_id>", methods=["POST"])
def mark_played(request_id):
    index = next((i for i, item in enumerate(request_queue) if item["id"] == request_id), None)

    if index is None:
        flash("Request not found.", "error")
    else:
        played_song = request_queue[index]["song_title"]
        request_queue.pop(index)
        flash(f"Marked '{played_song}' as played.", "success")

    return redirect(url_for("dj_view"))


@app.route("/admin")
def admin():
    total_tokens_spent = sum(user_data["tokens_spent"] for user_data in users.values())

    return render_template(
        "admin.html",
        total_tokens_purchased=tokens_purchased,
        total_tokens_spent=total_tokens_spent,
        unique_users=len(users),
        pending_requests=len(request_queue),
        users=users,
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
