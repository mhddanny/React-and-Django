from django.shortcuts import render
from django.contrib.auth.models import User
from rest_framework import generics
from.serializers import UserSerializer
from rest_framework.permissions import AllowAny, IsAuthenticated
from allauth.socialaccount.models import SocialToken, SocialAccount
from django.contrib.auth.decorators import login_required
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

User = get_user_model()

class UserList(generics.ListCreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

class UserCreate(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

class UserDetails(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'username'
    def get_object(self):
        return self.request.user
    
@login_required
def google_login_callback(request):
    access_token = request.GET.get('access_token')
    social_account = SocialAccount.objects.filter(provider='google', access_token=access_token).first()
    if social_account:
        user = social_account.user
        refresh = RefreshToken.for_user(user)
        return JsonResponse({
            'refresh': str(refresh),
            'access': str(refresh.access_token)
        })
    else:
        return JsonResponse({'error': 'Invalid access token'}, status=403)
    
@csrf_exempt
def validate_google_token(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            google_access_token = data.get('access_token')
            print('google_access_token', google_access_token)

            if not google_access_token:
                return JsonResponse({'detail': 'Access token is required'}, status=400)
            return JsonResponse({'valid': True}, status = 200)
        except json.JSONDecodeError:
            return JsonResponse({'detail': 'Invalid JSON payload'}, status=400)
        
    return JsonResponse({'detail': 'Invalid request method'}, status=405)

@csrf_exempt
def social_login(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        access_token = data.get('access_token')
        social_account = SocialAccount.objects.filter(provider='google', access_token=access_token).first()
        if social_account:
            user = social_account.user
            refresh = RefreshToken.for_user(user)
            return JsonResponse({
                'refresh': str(refresh),
                'access': str(refresh.access_token)
            })
        else:
            return JsonResponse({'error': 'Invalid access token'}, status=403)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

@csrf_exempt
@login_required
def user_logout(request):
    if request.method == 'POST':
        request.user.auth_token.delete()
        return JsonResponse({'message': 'Logged out successfully'})
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

@csrf_exempt
@login_required
def user_token_refresh(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        refresh_token = data.get('refresh_token')
        try:
            refresh = RefreshToken(refresh_token)
            access_token = refresh.access_token
            return JsonResponse({
                'access': str(access_token)
            })
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=403)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

@csrf_exempt
@login_required
def user_details(request):
    if request.method == 'GET':
        user = request.user
        serializer = UserSerializer(user)
        return JsonResponse(serializer.data)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    

@csrf_exempt
@login_required
def user_update(request):
    if request.method == 'PUT':
        user = request.user
        serializer = UserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return JsonResponse(serializer.data)
        else:
            return JsonResponse(serializer.errors, status=400)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)


@csrf_exempt
@login_required
def user_delete(request):
    if request.method == 'DELETE':
        user = request.user
        user.delete()
        return JsonResponse({'message': 'User deleted successfully'})
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=405)

