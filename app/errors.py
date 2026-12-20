from flask import jsonify

def error(code, message, status):
    return jsonify({"code": code, "message": message}), status
