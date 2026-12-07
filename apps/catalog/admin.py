from django.contrib import admin

from unfold.admin import ModelAdmin

from .models import Hoster, Location, Subnet, Tag


@admin.register(Location)
class LocationAdmin(ModelAdmin):
    list_display = ("name", "building", "floor", "room", "address", "is_active")
    list_filter = ("is_active", "building")
    search_fields = ("name", "building", "room", "address")


@admin.register(Hoster)
class HosterAdmin(ModelAdmin):
    list_display = ("name", "website", "support_email", "support_phone", "account_manager", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "website", "support_email")


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Subnet)
class SubnetAdmin(ModelAdmin):
    list_display = ("name", "cidr", "vlan", "gateway")
    list_filter = ("vlan",)
    search_fields = ("name", "cidr", "gateway")
