with open('extracted_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

routes_content = ""
in_class = False

for line in lines:
    if line.startswith("class "):
        in_class = True
    elif in_class and line.startswith("@app.route"):
        in_class = False
    
    if not in_class:
        routes_content += line

# Let's verify we didn't miss anything.
# Now inject routes_content into app.py before @app.route("/men")
with open('app.py', 'r', encoding='utf-8') as f:
    app_content = f.read()

men_idx = app_content.find('@app.route("/men")')
if men_idx != -1:
    app_content = app_content[:men_idx] + routes_content + "\n" + app_content[men_idx:]
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(app_content)
    print("Injected safely!")
else:
    print("Could not find /men")
