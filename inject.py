with open('app.py', 'r', encoding='utf-8') as f:
    app_content = f.read()

with open('extracted_routes.py', 'r', encoding='utf-8') as f:
    routes = f.read()

# Insert the routes right before @app.route("/upload"
upload_idx = app_content.find('@app.route(\n    "/upload"')
if upload_idx == -1:
    upload_idx = app_content.find('@app.route("/upload"')

new_content = app_content[:upload_idx] + routes + "\n" + app_content[upload_idx:]

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(new_content)
