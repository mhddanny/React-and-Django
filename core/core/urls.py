from django.contrib import admin
from django.urls import path, include
from api.views import *
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', UserList.as_view(), name='user-list'),
    path('api/users/create/', UserCreate.as_view(), name='user-create'),
    path('api/users/<str:username>/', UserDetails.as_view(), name='user-detail'),
    
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh_pair'),
    
    path('api/social/login/', social_login, name='social-login'),
    path('api/google/login/callback/', google_login_callback, name='google-login-callback'),
    path('api/logout/', user_logout, name='user-logout'),
    path('api/token/refresh/', user_token_refresh, name='user-token-refresh'),
    
    path('api/users/<str:username>/details/', user_details, name='user-details'),
    path('api/users/<str:username>/update/', user_update, name='user-update'),
    path('api/users/<str:username>/delete/', user_delete, name='user-delete'),

    path('api/accounts/', include('allauth.urls')),
    path('api-auth/', include('rest_framework.urls')),


    path('products/', include('product.urls')),

]
