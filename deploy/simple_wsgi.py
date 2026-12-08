from urllib.parse import parse_qs


def app(environ, start_response):
    # GET: строка после «?» лежит в QUERY_STRING
    get_params = parse_qs(environ.get("QUERY_STRING", ""))

    # POST: тело запроса читаем из wsgi.input ровно CONTENT_LENGTH байт
    post_params = {}
    if environ.get("REQUEST_METHOD") == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        body = environ["wsgi.input"].read(length).decode("utf-8")
        post_params = parse_qs(body)

    lines = ["GET parameters:"]
    lines += [f"  {k} = {', '.join(v)}" for k, v in get_params.items()]
    lines.append("POST parameters:")
    lines += [f"  {k} = {', '.join(v)}" for k, v in post_params.items()]

    data = "\n".join(lines).encode("utf-8")
    start_response("200 OK", [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(data))),
    ])
    return [data]