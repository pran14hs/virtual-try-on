with open('original_app.py', 'r', encoding='utf-16') as f:
    content = f.read()

start = content.find('@app.route("/")')
end_pos = content.find('@app.route("/upload"')

if start != -1 and end_pos != -1:
    with open('extracted_routes.py', 'w', encoding='utf-8') as out:
        out.write(content[start:end_pos])
    print('Routes successfully extracted.')
else:
    print('Could not find start or end bounds.')
