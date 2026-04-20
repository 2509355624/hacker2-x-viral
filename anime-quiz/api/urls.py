# -*- coding: utf-8 -*-
from django.urls import path
from . import views

urlpatterns = [
    path('analyze-avatar/', views.analyze_avatar, name='analyze_avatar'),
    path('analyze-quiz/', views.analyze_quiz, name='analyze_quiz'),
]
