from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _user(u):
    return {"id": u.id, "username": u.username, "name": u.get_full_name() or u.username}


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(username=request.data.get("username", ""), password=request.data.get("password", ""))
    if not user:
        return Response({"detail": "بيانات الدخول غير صحيحة / Invalid credentials"}, status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": _user(user)})


@api_view(["GET"])
def me(request):
    return Response(_user(request.user))


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def change_password(request):
    user = request.user
    if not user.check_password(request.data.get("current_password", "")):
        return Response({"current_password": ["كلمة المرور الحالية غير صحيحة"]}, status=400)
    new = request.data.get("new_password", "")
    if len(new) < 8:
        return Response({"new_password": ["8 أحرف على الأقل / At least 8 characters"]}, status=400)
    user.set_password(new)
    user.save()
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)
    return Response({"token": token.key})
