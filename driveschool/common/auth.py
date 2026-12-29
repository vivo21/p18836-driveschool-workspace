"""Small actor context used by the JSON API.

The exercise uses explicit actor request headers (or session values set by a
demo login) instead of a full production authentication system. The point of
the exercise is the booking and waitlist rules, not an identity provider.
"""
from django.http import JsonResponse


class ActorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        role = request.headers.get("X-Actor-Role") or request.session.get("actor_role")
        raw_id = request.headers.get("X-Actor-Id") or request.session.get("actor_id")
        try:
            actor_id = int(raw_id) if raw_id not in (None, "") else None
        except (TypeError, ValueError):
            actor_id = None
        request.actor_role = role
        request.actor_id = actor_id
        return self.get_response(request)


def actor(request):
    role = getattr(request, "actor_role", None)
    actor_id = getattr(request, "actor_id", None)
    if role is None:
        role = request.headers.get("X-Actor-Role") or request.session.get("actor_role")
    if actor_id is None:
        raw = request.headers.get("X-Actor-Id") or request.session.get("actor_id")
        try:
            actor_id = int(raw) if raw not in (None, "") else None
        except (TypeError, ValueError):
            actor_id = None
    return role, actor_id


def error(code, detail, status=409):
    return JsonResponse({"error": code, "detail": detail}, status=status)


def require_role(request, role):
    current_role, current_id = actor(request)
    if current_role is None or current_id is None:
        return None, error("auth_required", "缺少学员或教练身份。", 401)
    if current_role != role:
        return None, error("forbidden", "当前身份不能执行该操作。", 403)
    return current_id, None
