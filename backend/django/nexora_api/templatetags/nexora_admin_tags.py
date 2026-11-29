from django import template
from rest_framework_simplejwt.tokens import RefreshToken

register = template.Library()


@register.simple_tag(takes_context=True)
def get_user_jwt_token(context):
    """
    Returns a valid JWT access token for the authenticated Django user,
    enabling full enterprise API execution from Django Admin.
    """
    request = context.get("request")
    if request and hasattr(request, "user") and request.user.is_authenticated:
        try:
            return str(RefreshToken.for_user(request.user).access_token)
        except Exception:
            pass
    return ""
