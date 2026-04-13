from django.contrib import admin
from .models import Item, Category, UserProfile, WishList, Message, ItemImage


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'icon']
    prepopulated_fields = {'slug': ('name',)}


class ItemImageInline(admin.TabularInline):
    model = ItemImage
    extra = 0
    fields = ['image', 'is_primary', 'sort_order']


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['title', 'seller', 'category', 'price', 'listing_type', 'status', 'created_at']
    list_filter = ['status', 'listing_type', 'category']
    search_fields = ['title', 'description', 'seller__username']
    inlines = [ItemImageInline]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'hostel']


admin.site.register(WishList)
admin.site.register(Message)
