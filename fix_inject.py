with open('app.py', 'r', encoding='utf-8') as f:
    app_content = f.read()

# The bad injection starts at @app.route("/") which is line 2097.
# Let's find the start of the bad injection
bad_start = app_content.find('@app.route("/")\n@login_required\ndef home():')

# The bad injection ends where the original @app.route("/upload" starts
bad_end = app_content.find('@app.route(\n    "/upload",\n    methods=["GET", "POST"]\n)')
if bad_end == -1:
    bad_end = app_content.find('@app.route("/upload"')

# Remove the bad injection
if bad_start != -1 and bad_end != -1 and bad_end > bad_start:
    app_content = app_content[:bad_start] + app_content[bad_end:]
    print("Removed bad injection.")

# Now we need to inject the proper routes.
# But wait, did I delete @app.route("/") and others?
# In origin/main, the routes are:
# @app.route("/men")
# def men():
#     return render_template("men.html", products=CATALOG_MEN, active="men")
# 
# @app.route("/women")
# def women():
#     return render_template("women.html", products=CATALOG_WOMEN, active="women")
# 
# @app.route("/men/tryon/<int:pid>")
# def try_on_men(pid):
#     global active_catalog
#     active_catalog = "men"
#     tryon_loop(pid)
#     return redirect(url_for("men"))
# 
# @app.route("/women/tryon/<int:pid>")
# def try_on_women(pid):
#     global active_catalog
#     active_catalog = "women"
#     tryon_loop(pid)
#     return redirect(url_for("women"))
#
# But where are /, /login, /signup? Are they further up?
# Let's check if they exist in app.py before the bad_start!
print("Is / in app?", '@app.route("/")' in app_content[:bad_start])
print("Is /login in app?", '@app.route("/login"' in app_content[:bad_start])

# If they exist, we ONLY need to restore /men, /women, and /tryon routes!
routes_to_add = """
@app.route("/men")
def men():
    return render_template("men.html", products=CATALOG_MEN, active="men")

@app.route("/women")
def women():
    return render_template("women.html", products=CATALOG_WOMEN, active="women")

@app.route("/men/tryon/<int:pid>")
def try_on_men(pid):
    global active_catalog
    active_catalog = "men"
    tryon_loop(pid)
    return redirect(url_for("men"))

@app.route("/women/tryon/<int:pid>")
def try_on_women(pid):
    global active_catalog
    active_catalog = "women"
    tryon_loop(pid)
    return redirect(url_for("women"))

"""

if '@app.route("/men")' not in app_content[:bad_start]:
    upload_idx = app_content.find('@app.route(\n    "/upload"')
    if upload_idx == -1:
        upload_idx = app_content.find('@app.route("/upload"')
    app_content = app_content[:upload_idx] + routes_to_add + app_content[upload_idx:]
    print("Added missing routes.")

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(app_content)
