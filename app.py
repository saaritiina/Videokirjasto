"""Flask routes and application logic for the video library."""

import secrets
import sqlite3
import math
from urllib.parse import urlsplit
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import config

import user
import comments
import videos

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

"""Constants for input validation"""
USERNAME_MAX = 16
PASSWORD_MAX = 128

"""Constants for video link input validation"""
TITLE_MAX = 300
URL_MAX = 2048
CLASS_NAME_MAX = 40
NEW_CLASSES_MAX = 10
CLASS_NAME_TOTAL_MAX = 409

"""Constants for search query validation"""
SEARCH_QUERY_MAX = 100

"""Constants for pagination"""
PAGE_SIZE = 20


def check_csrf():
    """Reject a request with a missing or invalid CSRF token."""
    if request.form.get("csrf_token") != session.get("csrf_token"):
        abort(403)

def show_errors(errors):
    """Flash each validation error to the user."""
    for error in errors:
        flash("VIRHE: " + error)

def validate_link(title, web_url):
    """Return validation errors for a video title and website URL."""
    errors = []

    if not title:
        errors.append("Videon nimi on pakollinen.")
    elif len(title) > TITLE_MAX:
        errors.append(f"Videon nimi saa olla enintään {TITLE_MAX} merkkiä.")

    if not web_url:
        errors.append("Verkkosivun osoite on pakollinen.")
    elif len(web_url) > URL_MAX:
        errors.append(f"Osoite saa olla enintään {URL_MAX} merkkiä.")
    elif any(character.isspace() for character in web_url):
        errors.append("Osoitteessa ei saa olla välilyöntejä.")
    else:
        try:
            parsed_url = urlsplit(web_url)
            if (parsed_url.scheme.lower() not in ("http", "https")
                or not parsed_url.hostname):
                errors.append(
                    "Anna kelvollinen http- tai https-verkkosivun osoite.")

        except ValueError:
            errors.append("Verkkosivun osoite ei ole kelvollinen.")

    return errors

def validate_new_classes(value):
    """Return validation errors for comma-separated class names."""
    errors = []

    names = [
        name.strip()
        for name in value.split(",")
        if name.strip()]

    normalized_names = [name.upper() for name in names]
    if len(set(normalized_names)) != len(normalized_names):
        errors.append(
            "Samaa luokkaa ei voi lisätä useita kertoja eri kirjainkoolla "
            "kirjoitettuna.")

    if len(value) > CLASS_NAME_TOTAL_MAX:
        errors.append(f"Uusien luokkien kenttä saa olla enintään "
                      f"{CLASS_NAME_TOTAL_MAX} merkkiä.")

    if len(names) > NEW_CLASSES_MAX:
        errors.append(f"Kerralla voi lisätä enintään {NEW_CLASSES_MAX} luokkaa.")

    if any(len(name) > CLASS_NAME_MAX for name in names):
        errors.append(f"Luokan nimi saa olla enintään {CLASS_NAME_MAX} merkkiä.")

    existing_names = {
        item["name"].casefold()
        for item in videos.get_classes()}

    already_existing = sorted({
        name for name in names
        if name.casefold() in existing_names})

    if already_existing:
        errors.append(
            "Nämä luokat ovat jo olemassa. Valitse ne listasta: "
            + ", ".join(already_existing)
            + ".")

    return errors

def get_validated_link_form_data():
    """Read and validate video-link form data."""
    title = request.form.get("title", "").strip()
    web_url = request.form.get("youtube_url", "").strip()
    new_classes = request.form.get("new_classes", "").strip()

    errors = validate_link(title, web_url)
    errors += validate_new_classes(new_classes)

    selected_class_ids = [
        int(value)
        for value in request.form.getlist("class_ids")
        if value.isdigit()]

    return title, web_url, new_classes, errors, selected_class_ids

@app.errorhandler(400)
def bad_request(_error):
    """Render the application page for a bad request."""
    return render_template(
        "message.html",
        message="Pyyntö ei ollut kelvollinen. Tarkista tiedot ja yritä uudelleen.",
        back_url="/",
        button_text="Etusivulle"
    ), 400

@app.errorhandler(403)
def forbidden(_error):
    """Render the application page for a forbidden request."""
    return render_template(
        "message.html",
        message="Pyyntöä ei hyväksytty. Päivitä sivu ja yritä uudelleen.",
        back_url="/",
        button_text="Etusivulle"
    ), 403

@app.errorhandler(404)
def not_found(_error):
    """Render the application page for a missing resource."""
    return render_template(
        "message.html",
        message="Pyydettyä sisältöä ei löytynyt.",
        back_url="/",
        button_text="Etusivulle"
    ), 404

@app.before_request
def ensure_csrf_token():
    """Create a CSRF token for the current session if needed."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex()

@app.route("/")
def index():
    """Show the homepage and search video links."""
    if "user_id" not in session:
        return render_template(
            "index.html",
            SEARCH_QUERY_MAX=SEARCH_QUERY_MAX
        )

    raw_query = request.args.get("query", "")

    if len(raw_query) > SEARCH_QUERY_MAX:
        show_errors([
            f"Hakusana saa olla enintään {SEARCH_QUERY_MAX} merkkiä."
        ])
        return render_template(
            "index.html",
            links=[],
            query=raw_query,
            page=1,
            total_pages=1,
            SEARCH_QUERY_MAX=SEARCH_QUERY_MAX
        )

    query = raw_query.strip()
    page = request.args.get("page", default=1, type=int)

    total_links = videos.count_search_links(query)
    total_pages = max(1, math.ceil(total_links / PAGE_SIZE))

    if page < 1:
        return redirect(url_for("index", query=query, page=1))

    if page > total_pages:
        return redirect(url_for("index", query=query, page=total_pages))

    offset = PAGE_SIZE * (page - 1)
    links = videos.search_links(query, PAGE_SIZE, offset)

    return render_template(
        "index.html",
        links=links,
        query=query,
        page=page,
        total_pages=total_pages,
        SEARCH_QUERY_MAX=SEARCH_QUERY_MAX
    )

@app.route("/create", methods=["POST"])
def create():
    """Validate and create a user account."""
    check_csrf()

    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")

    # All errors are collected in a list and displayed to the user at once.
    errors= []

    if not username:
        errors.append("Käyttäjätunnus on pakollinen.")
    elif len(username) > USERNAME_MAX:
        errors.append(f"Käyttäjätunnus saa olla enintään {USERNAME_MAX} merkkiä.")
    elif user.get_by_username(username):
        errors.append("Käyttäjätunnus on jo käytössä.")

    if not password1.strip():
        errors.append("Salasana on pakollinen.")
    if not password2.strip():
        errors.append("Salasanan vahvistus on pakollinen.")
    if password1 and password2 and password1 != password2:
        errors.append("Salasanat eivät täsmää.")
    if len(password1) > PASSWORD_MAX or len(password2) > PASSWORD_MAX:
        errors.append(f"Salasana saa olla enintään {PASSWORD_MAX} merkkiä.")

    if errors:
        show_errors(errors)
        return render_template(
            "register.html",
            username=username,
            USERNAME_MAX=USERNAME_MAX,
            PASSWORD_MAX=PASSWORD_MAX)

    password_hash = generate_password_hash(password1)

    try:
        user.create(username, password_hash)
    except sqlite3.IntegrityError:
        show_errors(["Käyttäjätunnus on jo käytössä."])
        return render_template(
            "register.html",
            username=username,
            USERNAME_MAX=USERNAME_MAX,
            PASSWORD_MAX=PASSWORD_MAX)

    return render_template(
        "message.html",
        message="Tunnus luotu. Jatka kirjautumaan sisään.",
        back_url="/login",
        button_text="Kirjaudu sisään")

@app.route("/register")
def register():
    """Display the user registration form."""
    return render_template(
        "register.html",
        username="",
        USERNAME_MAX=USERNAME_MAX,
        PASSWORD_MAX=PASSWORD_MAX
    )

@app.route("/login")
def login_page():
    """Display the login form."""
    return render_template(
        "login.html",
        username="",
        USERNAME_MAX=USERNAME_MAX,
        PASSWORD_MAX=PASSWORD_MAX)

@app.route("/login", methods=["POST"])
def login():
    """Validate credentials and log the user in."""
    check_csrf()

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    errors = []

    if not username:
        errors.append("Käyttäjätunnus on pakollinen.")
    elif len(username) > USERNAME_MAX:
        errors.append(
            f"Käyttäjätunnus saa olla enintään {USERNAME_MAX} merkkiä.")

    if not password.strip():
        errors.append("Salasana on pakollinen.")
    if len(password) > PASSWORD_MAX:
        errors.append(
            f"Salasana saa olla enintään {PASSWORD_MAX} merkkiä.")

    if errors:
        show_errors(errors)
        return render_template(
            "login.html",
            username=username,
            USERNAME_MAX=USERNAME_MAX,
            PASSWORD_MAX=PASSWORD_MAX)

    result = user.get_by_username(username)

    if not result or not check_password_hash(
        result[0]["password_hash"], password):
        show_errors(["Käyttäjätunnus tai salasana on virheellinen."])
        return render_template(
            "login.html",
            username=username,
            USERNAME_MAX=USERNAME_MAX,
            PASSWORD_MAX=PASSWORD_MAX)

    session["user_id"] = result[0]["id"]
    session["username"] = username

    session["csrf_token"] = secrets.token_hex()

    return redirect("/")

@app.route("/logout", methods=["POST"])
def logout():
    """Log the current user out."""
    check_csrf()
    session.clear()
    return redirect("/")

@app.route("/add_link", methods= ["GET", "POST"])
def add_link():
    """Display and process the form for adding a video link."""
    # If user is no longer logged in they will be redirected to login page
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "GET":
        return render_template(
            "link_form.html",
            heading="Lisää videolinkki",
            form_action="/add_link",
            title="",
            youtube_url="",
            classes= videos.get_classes(),
            selected_class_ids=[],
            button_text="Lisää linkki",
            TITLE_MAX=TITLE_MAX,
            URL_MAX=URL_MAX,
            CLASS_NAME_MAX=CLASS_NAME_MAX,
            NEW_CLASSES_MAX=NEW_CLASSES_MAX,
            CLASS_NAME_TOTAL_MAX=CLASS_NAME_TOTAL_MAX)

    check_csrf()

    title, web_url, new_classes, errors, selected_class_ids = (
        get_validated_link_form_data())

    if errors:
        show_errors(errors)
        return render_template(
            "link_form.html",
            heading="Lisää videolinkki",
            form_action="/add_link",
            title=title,
            youtube_url=web_url,
            new_classes=new_classes,
            classes=videos.get_classes(),
            selected_class_ids=selected_class_ids,
            button_text="Lisää linkki",
            TITLE_MAX=TITLE_MAX,
            URL_MAX=URL_MAX,
            CLASS_NAME_MAX=CLASS_NAME_MAX,
            NEW_CLASSES_MAX=NEW_CLASSES_MAX,
            CLASS_NAME_TOTAL_MAX=CLASS_NAME_TOTAL_MAX)

    link_id= videos.create_link(title, web_url, session["user_id"])
    videos.save_link_classes(link_id)

    return redirect("/")

@app.route("/edit_link/<int:link_id>", methods=["GET", "POST"])
def edit_link(link_id):
    """Display and process the form for editing an owned video link."""
    if "user_id" not in session:
        return redirect("/login")

    # It is only allowed to edit the links that you have added.
    # Search for the links that has the same user_id that is logged in.
    result = videos.get_owned_link(link_id, session["user_id"])

    if not result:
        flash("Vain omia videolinkkejä voi muokata.")
        return redirect("/")

    link = result[0]

    if request.method == "POST":
        check_csrf()

        title, web_url, new_classes, errors, selected_class_ids = (
            get_validated_link_form_data())


        if errors:
            show_errors(errors)
            return render_template(
                "link_form.html",
                heading="Muokkaa videolinkkiä",
                form_action=f"/edit_link/{link_id}",
                title=title,
                youtube_url=web_url,
                new_classes=new_classes,
                classes=videos.get_classes(),
                selected_class_ids=selected_class_ids,
                button_text="Tallenna muutokset",
                TITLE_MAX=TITLE_MAX,
                URL_MAX=URL_MAX,
                CLASS_NAME_MAX=CLASS_NAME_MAX,
                NEW_CLASSES_MAX=NEW_CLASSES_MAX,
                CLASS_NAME_TOTAL_MAX=CLASS_NAME_TOTAL_MAX)

        videos.update_link(
            link_id,
            session["user_id"],
            title,
            web_url)

        videos.save_link_classes(link_id)
        return redirect("/")

    selected = videos.get_selected_classes(link_id)

    return render_template(
        "link_form.html",
        heading="Muokkaa videolinkkiä",
        form_action=f"/edit_link/{link_id}",
        title=link["title"],
        youtube_url=link["youtube_url"],
        classes=videos.get_classes(),
        selected_class_ids=[int(item["class_id"]) for item in selected],
        button_text="Tallenna muutokset",
        TITLE_MAX=TITLE_MAX,
        URL_MAX=URL_MAX,
        CLASS_NAME_MAX=CLASS_NAME_MAX,
        NEW_CLASSES_MAX=NEW_CLASSES_MAX,
        CLASS_NAME_TOTAL_MAX=CLASS_NAME_TOTAL_MAX)

@app.route("/link/<int:link_id>")
def link_detail(link_id):
    """Display a video link, its classes, and its comments."""
    if "user_id" not in session:
        return redirect("/login")

    result = videos.get_link_details(link_id)

    if not result:
        abort(404)

    classes = videos.get_link_classes(link_id)

    comment_list = comments.get_comments(link_id)

    return render_template(
        "link_page.html",
        link=result[0],
        classes=classes,
        comments=comment_list)

@app.route("/delete_link/<int:link_id>", methods=["POST"])
def delete_link(link_id):
    """Delete a video link owned by the current user."""
    if "user_id" not in session:
        return redirect("/login")
    check_csrf()

    if not videos.get_owned_link(link_id, session["user_id"]):
        flash("Videolinkkiä ei löytynyt tai sitä ei ole oikeutta poistaa.")
        return redirect("/")

    videos.delete_link(link_id, session["user_id"])
    return redirect("/")

@app.route("/new_comment", methods=["POST"])
def new_comment():
    """Validate and add a comment to a video link."""
    if "user_id" not in session:
        return redirect("/login")
    check_csrf()

    content = request.form.get("content", "").strip()
    video_link_id = request.form.get("video_link_id", type=int)

    if not video_link_id:
        abort(400)

    result = videos.get_link_details(video_link_id)
    if not result:
        abort(404)

    errors = []

    if not content:
        errors.append("Kommentti ei voi olla tyhjä.")

    elif len(content) > 1000:
        errors.append("Kommentti saa olla enintään 1000 merkkiä.")

    if errors:
        show_errors(errors)

        return render_template(
            "link_page.html",
            link=result[0],
            classes=videos.get_link_classes(video_link_id),
            comments=comments.get_comments(video_link_id),
            comment_content=content)

    comments.add_comment(
        content,
        session["user_id"],
        video_link_id)

    return redirect("/link/" + str(video_link_id))

@app.route("/delete_comment/<int:comment_id>", methods=["POST"])
def delete_comment(comment_id):
    """Delete a comment owned by the current user."""
    if "user_id" not in session:
        return redirect("/login")
    check_csrf()

    video_link_id = comments.remove_comment(
        comment_id,
        session["user_id"])

    if video_link_id is None:
        abort(404)

    return redirect("/link/" + str(video_link_id))

@app.route("/user/<int:user_id>")
def user_profile(user_id):
    """Display a user's profile and activity counts."""
    if "user_id" not in session:
        return redirect("/login")

    result = user.get_by_id(user_id)

    if not result:
        abort(404)

    profile_user = result[0]
    user_links = videos.get_by_user(user_id)
    comment_count = comments.count_by_user(user_id)

    return render_template(
        "user_profile.html",
        user=profile_user,
        links=user_links,
        video_count=len(user_links),
        comment_count=comment_count)
