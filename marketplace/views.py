from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.contrib import messages
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q, Count
from django.http import JsonResponse
from django.urls import reverse
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST, require_http_methods
from django.core.exceptions import PermissionDenied
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
import json
import logging

from .models import Item, Category, UserProfile, WishList, Message, ItemImage
from .serializers import ItemSerializer, ItemCreateSerializer, CategorySerializer
from .forms import SecureRegisterForm, SecureLoginForm, ProfileForm, ItemForm

# Set up logging
logger = logging.getLogger(__name__)


def build_conversation_threads(user, limit=None):
    messages_qs = Message.objects.filter(
        Q(sender=user) | Q(receiver=user)
    ).select_related('sender', 'receiver', 'item').order_by('-created_at')

    threads = []
    seen_keys = set()

    for message in messages_qs:
        counterpart = message.receiver if message.sender_id == user.id else message.sender
        thread_key = (message.item_id, counterpart.id)
        if thread_key in seen_keys:
            continue

        seen_keys.add(thread_key)
        unread_count = Message.objects.filter(
            item=message.item,
            sender=counterpart,
            receiver=user,
            is_read=False,
        ).count()
        threads.append({
            'item': message.item,
            'counterpart': counterpart,
            'last_message': message,
            'unread_count': unread_count,
        })

        if limit and len(threads) >= limit:
            break

    return threads


def get_conversation_or_404(user, item_pk, username):
    item = get_object_or_404(Item.objects.select_related('seller'), pk=item_pk)
    counterpart = get_object_or_404(User, username=username)

    if counterpart == user:
        raise PermissionDenied('You cannot open a conversation with yourself.')
    if user != item.seller and counterpart != item.seller:
        raise PermissionDenied('This conversation is not available.')
    if user == item.seller and not Message.objects.filter(
        item=item,
        sender=counterpart,
        receiver=user,
    ).exists() and not Message.objects.filter(
        item=item,
        sender=user,
        receiver=counterpart,
    ).exists():
        raise PermissionDenied('This conversation is not available.')

    return item, counterpart


def sync_item_media(item, uploaded_images=None, cover_index=None, remove_image_ids=''):
    uploaded_images = uploaded_images or []
    remove_ids = [int(value) for value in remove_image_ids.split(',') if value.strip().isdigit()]

    if remove_ids:
        item.images.filter(id__in=remove_ids).delete()

    existing_images = list(item.images.order_by('sort_order', 'id'))
    next_sort_order = existing_images[-1].sort_order + 1 if existing_images else 0

    for image_file in uploaded_images:
        existing_images.append(
            ItemImage.objects.create(
                item=item,
                image=image_file,
                sort_order=next_sort_order,
            )
        )
        next_sort_order += 1

    gallery = list(item.images.order_by('sort_order', 'id'))
    if not gallery and item.image:
        gallery = [
            ItemImage.objects.create(
                item=item,
                image=item.image.name,
                is_primary=True,
                sort_order=0,
            )
        ]

    selected_cover = None
    if gallery:
        chosen_index = cover_index if cover_index is not None and 0 <= cover_index < len(gallery) else 0
        selected_cover = gallery[chosen_index]
        for index, image in enumerate(gallery):
            is_primary = image.id == selected_cover.id
            updates = []
            if image.sort_order != index:
                image.sort_order = index
                updates.append('sort_order')
            if image.is_primary != is_primary:
                image.is_primary = is_primary
                updates.append('is_primary')
            if updates:
                image.save(update_fields=updates)

    if selected_cover:
        if item.image.name != selected_cover.image.name:
            item.image.name = selected_cover.image.name
            item.save(update_fields=['image'])
    elif item.image:
        item.image.delete(save=False)
        item.image = None
        item.save(update_fields=['image'])


# ─── Page Views ────────────────────────────────────────────────────────────────

def home(request):
    featured = Item.objects.filter(status='active').select_related('category', 'seller').prefetch_related('images').order_by('-views')[:6]
    recent = Item.objects.filter(status='active').select_related('category', 'seller').prefetch_related('images').order_by('-created_at')[:8]
    categories = Category.objects.annotate(item_count=Count('item')).order_by('-item_count')
    stats = {
        'total_items': Item.objects.filter(status='active').count(),
        'total_users': User.objects.count(),
        'total_categories': Category.objects.count(),
    }
    return render(request, 'marketplace/home.html', {
        'featured': featured,
        'recent': recent,
        'categories': categories,
        'stats': stats,
    })


def item_list(request):
    items = Item.objects.filter(status='active').select_related('category', 'seller').prefetch_related('images')
    categories = Category.objects.all()
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category', '')
    listing_type = request.GET.get('type', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    sort = request.GET.get('sort', '-created_at')

    if query:
        items = items.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if category_slug:
        items = items.filter(category__slug=category_slug)
    if listing_type:
        items = items.filter(listing_type=listing_type)
    if min_price:
        try:
            items = items.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            items = items.filter(price__lte=float(max_price))
        except ValueError:
            pass

    valid_sorts = ['-created_at', 'created_at', 'price', '-price', '-views']
    if sort in valid_sorts:
        items = items.order_by(sort)

    return render(request, 'marketplace/item_list.html', {
        'items': items,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
        'selected_type': listing_type,
        'min_price': min_price,
        'max_price': max_price,
        'sort': sort,
        'total_count': items.count(),
    })


def item_detail(request, pk):
    item = get_object_or_404(
        Item.objects.select_related('category', 'seller').prefetch_related('images'),
        pk=pk
    )
    Item.objects.filter(pk=pk).update(views=item.views + 1)
    is_wishlisted = False
    if request.user.is_authenticated:
        is_wishlisted = WishList.objects.filter(user=request.user, item=item).exists()
    related = Item.objects.filter(category=item.category, status='active').select_related('category', 'seller').prefetch_related('images').exclude(pk=pk)[:4]
    return render(request, 'marketplace/item_detail.html', {
        'item': item,
        'is_wishlisted': is_wishlisted,
        'related': related,
    })


@login_required
@never_cache
@csrf_protect
def item_create(request):
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, include_status=False)
        if form.is_valid():
            try:
                with transaction.atomic():
                    item = form.save(commit=False)
                    item.seller = request.user
                    item.status = 'active'

                    suspicious_words = ['spam', 'scam', 'fake', 'test', 'xxx']
                    title_lower = item.title.lower()
                    desc_lower = item.description.lower()

                    if any(word in title_lower or word in desc_lower for word in suspicious_words):
                        logger.warning(f"Suspicious listing attempt by {request.user.username}: {item.title}")
                        messages.error(request, 'Your listing contains inappropriate content. Please review and try again.')
                        return render(request, 'marketplace/item_form.html', {
                            'form': form,
                            'action': 'Create',
                            'existing_images': [],
                        })

                    item.save()
                    sync_item_media(
                        item,
                        uploaded_images=form.cleaned_data.get('images'),
                        cover_index=form.cleaned_data.get('cover_image_index'),
                    )
                logger.info(f"New listing created by {request.user.username}: {item.title}")
                messages.success(request, 'Listing created successfully!')
                return redirect('item_detail', pk=item.pk)
            except Exception as e:
                logger.error(f"Error creating listing for {request.user.username}: {str(e)}")
                messages.error(request, 'An error occurred while creating your listing. Please try again.')
        else:
            logger.warning(f"Invalid listing form submission by {request.user.username}")
    else:
        form = ItemForm(include_status=False)

    return render(request, 'marketplace/item_form.html', {
        'form': form,
        'action': 'Create',
        'existing_images': [],
    })


@login_required
def item_edit(request, pk):
    item = get_object_or_404(Item.objects.prefetch_related('images'), pk=pk, seller=request.user)
    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, instance=item, include_status=True)
        if form.is_valid():
            with transaction.atomic():
                item = form.save()
                sync_item_media(
                    item,
                    uploaded_images=form.cleaned_data.get('images'),
                    cover_index=form.cleaned_data.get('cover_image_index'),
                    remove_image_ids=form.cleaned_data.get('remove_image_ids', ''),
                )
            messages.success(request, 'Listing updated successfully!')
            return redirect('item_detail', pk=item.pk)
    else:
        form = ItemForm(instance=item, include_status=True)
    return render(request, 'marketplace/item_form.html', {
        'form': form,
        'action': 'Edit',
        'item': item,
        'existing_images': item.gallery_images,
    })


@login_required
def item_delete(request, pk):
    item = get_object_or_404(Item, pk=pk, seller=request.user)
    if request.method == 'POST':
        item.delete()
        messages.success(request, 'Listing deleted.')
        return redirect('dashboard')
    return render(request, 'marketplace/item_confirm_delete.html', {'item': item})


@login_required
def dashboard(request):
    user_items = Item.objects.filter(seller=request.user).select_related('category').prefetch_related('images')
    active_items = user_items.filter(status='active')
    wishlist = WishList.objects.filter(user=request.user).select_related('item', 'item__category').prefetch_related('item__images')
    unread_messages = Message.objects.filter(receiver=request.user, is_read=False).count()
    conversation_threads = build_conversation_threads(request.user, limit=8)

    stats = {
        'total_listings': user_items.count(),
        'active_listings': active_items.count(),
        'sold_items': user_items.filter(status='sold').count(),
        'wishlist_count': wishlist.count(),
        'total_views': sum(i.views for i in user_items),
        'unread_messages': unread_messages,
    }
    return render(request, 'marketplace/dashboard.html', {
        'user_items': user_items[:5],
        'wishlist': wishlist[:5],
        'stats': stats,
        'conversation_threads': conversation_threads,
    })


@never_cache
@csrf_protect
def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = SecureRegisterForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                user.is_active = True
                user.save(update_fields=['is_active'])

                login(request, user)
                logger.info(f"New user registered: {user.username} ({user.email})")
                messages.success(request, f'Welcome to Kiraya, {user.first_name}! Your account has been created successfully.')
                return redirect('home')
            except Exception as e:
                logger.error(f"Registration error for {form.cleaned_data.get('username')}: {str(e)}")
                messages.error(request, 'An error occurred during registration. Please try again.')
        else:
            logger.warning(f"Invalid registration attempt from IP: {request.META.get('REMOTE_ADDR')}")
    else:
        form = SecureRegisterForm()

    return render(request, 'marketplace/register.html', {'form': form})


@never_cache
@csrf_protect
def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = SecureLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            remember_me = form.cleaned_data.get('remember_me', False)

            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    logger.info(f"User logged in: {username}")

                    # Handle remember me
                    if not remember_me:
                        request.session.set_expiry(0)  # Session expires when browser closes
                    else:
                        request.session.set_expiry(86400 * 30)  # 30 days

                    next_url = request.GET.get('next', 'home')
                    return redirect(next_url)
                else:
                    messages.error(request, 'Your account is not active. Please contact support.')
                    logger.warning(f"Inactive user login attempt: {username}")
            else:
                messages.error(request, 'Invalid username or password.')
                logger.warning(f"Failed login attempt for username: {username} from IP: {request.META.get('REMOTE_ADDR')}")
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SecureLoginForm()

    return render(request, 'marketplace/login.html', {'form': form})


@login_required
@require_http_methods(['POST'])
@csrf_protect
def logout_view(request):
    logger.info(f"User logged out: {request.user.username}")
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('home')


@never_cache
@csrf_protect
def password_reset_request(request):
    if request.user.is_authenticated:
        return redirect('home')

    preview_reset_links = []
    email_sent = False

    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()
            associated_users = User.objects.filter(email__iexact=email)
            if associated_users.exists():
                for user in associated_users:
                    subject = "Password Reset Requested - Kiraya"
                    email_template_name = "marketplace/password_reset_email.txt"
                    uid = urlsafe_base64_encode(force_bytes(user.pk))
                    token = default_token_generator.make_token(user)
                    reset_path = reverse(
                        'password_reset_confirm',
                        kwargs={
                            'uidb64': uid,
                            'token': token,
                        }
                    )
                    reset_link = request.build_absolute_uri(reset_path)
                    c = {
                        "email": user.email,
                        'domain': request.get_host(),
                        'site_name': 'Kiraya',
                        "uid": uid,
                        "user": user,
                        'token': token,
                        'protocol': 'https' if request.is_secure() else 'http',
                        'reset_link': reset_link,
                    }
                    email_content = render_to_string(email_template_name, c)
                    try:
                        send_mail(subject, email_content, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
                        logger.info(f"Password reset email sent to: {user.email}")
                        email_sent = True
                        if settings.DEBUG:
                            preview_reset_links.append({'email': user.email, 'url': reset_link})
                    except Exception as e:
                        logger.error(f"Failed to send password reset email to {user.email}: {str(e)}")
                        messages.error(request, 'We could not send the reset email right now. Please check email settings and try again.')
                        return render(request, 'marketplace/password_reset.html', {'form': form})

            if email_sent:
                messages.success(request, 'Password reset instructions have been generated. Check your email for the reset link.')
            else:
                messages.success(request, 'If an account with that email exists, a password reset link has been sent.')

            return render(request, 'marketplace/password_reset.html', {
                'form': PasswordResetForm(),
                'email_sent': email_sent,
                'preview_reset_links': preview_reset_links,
            })
    else:
        form = PasswordResetForm()

    return render(request, 'marketplace/password_reset.html', {
        'form': form,
        'email_sent': email_sent,
        'preview_reset_links': preview_reset_links,
    })


@never_cache
@csrf_protect
def password_reset_confirm(request, uidb64=None, token=None):
    if request.user.is_authenticated:
        return redirect('home')

    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            form = SetPasswordForm(user, request.POST)
            if form.is_valid():
                form.save()
                logger.info(f"Password reset successful for user: {user.username}")
                messages.success(request, 'Your password has been reset successfully!')
                return redirect('login')
        else:
            form = SetPasswordForm(user)
        return render(request, 'marketplace/password_reset_confirm.html', {'form': form, 'validlink': True})
    else:
        return render(request, 'marketplace/password_reset_confirm.html', {'form': None, 'validlink': False})


@login_required
@never_cache
@csrf_protect
def password_change(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            logger.info(f"Password changed for user: {user.username}")
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'marketplace/password_change.html', {'form': form})


@login_required
@never_cache
@csrf_protect
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            form.save()
            messages.success(request, 'Profile updated!')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile, user=request.user)
    return render(request, 'marketplace/profile.html', {'form': form, 'profile': profile})


def user_public_profile(request, username):
    seller = get_object_or_404(User, username=username)
    items = Item.objects.filter(seller=seller, status='active').select_related('category').prefetch_related('images')
    profile, _ = UserProfile.objects.get_or_create(user=seller)
    return render(request, 'marketplace/public_profile.html', {
        'seller': seller, 'items': items, 'profile': profile
    })


# ─── AJAX Views ────────────────────────────────────────────────────────────────

@login_required
@require_POST
def toggle_wishlist(request, pk):
    item = get_object_or_404(Item, pk=pk)
    wl, created = WishList.objects.get_or_create(user=request.user, item=item)
    if not created:
        wl.delete()
        return JsonResponse({'status': 'removed', 'count': item.wishlisted_by.count()})
    return JsonResponse({'status': 'added', 'count': item.wishlisted_by.count()})


@login_required
@require_POST
def send_message(request, item_pk):
    item = get_object_or_404(Item, pk=item_pk)
    try:
        data = json.loads(request.body)
        content = data.get('message', '').strip()
    except Exception:
        content = request.POST.get('message', '').strip()

    if not content:
        return JsonResponse({'error': 'Empty message'}, status=400)
    if item.seller == request.user:
        return JsonResponse({'error': 'Cannot message yourself'}, status=400)

    msg = Message.objects.create(
        sender=request.user,
        receiver=item.seller,
        item=item,
        content=content,
    )
    return JsonResponse({
        'status': 'sent',
        'message': msg.content,
        'sender': msg.sender.get_full_name() or msg.sender.username,
        'receiver': msg.receiver.get_full_name() or msg.receiver.username,
        'thread_url': reverse('conversation_detail', args=[item.pk, msg.receiver.username]),
        'created_at': msg.created_at.strftime('%b %d, %H:%M'),
    })


@login_required
@never_cache
@csrf_protect
def conversation_detail(request, item_pk, username):
    item, counterpart = get_conversation_or_404(request.user, item_pk, username)

    thread_messages = Message.objects.filter(
        item=item
    ).filter(
        Q(sender=request.user, receiver=counterpart) |
        Q(sender=counterpart, receiver=request.user)
    ).select_related('sender', 'receiver').order_by('created_at')

    Message.objects.filter(
        item=item,
        sender=counterpart,
        receiver=request.user,
        is_read=False,
    ).update(is_read=True)

    if request.method == 'POST':
        content = request.POST.get('message', '').strip()
        if not content:
            messages.error(request, 'Please enter a message before sending.')
        else:
            Message.objects.create(
                sender=request.user,
                receiver=counterpart,
                item=item,
                content=content,
            )
            messages.success(request, 'Reply sent.')
            return redirect('conversation_detail', item_pk=item.pk, username=counterpart.username)

    return render(request, 'marketplace/conversation_detail.html', {
        'item': item,
        'counterpart': counterpart,
        'thread_messages': thread_messages,
    })


@require_http_methods(['GET'])
def search_suggestions(request):
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'results': []})
    items = Item.objects.filter(
        Q(title__icontains=q) | Q(category__name__icontains=q),
        status='active'
    ).values('id', 'title', 'price', 'listing_type')[:6]
    return JsonResponse({'results': list(items)})


# ─── REST API Views ────────────────────────────────────────────────────────────

class ItemListCreateAPI(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = Item.objects.filter(status='active').select_related('category', 'seller').prefetch_related('images')
        q = self.request.query_params.get('q')
        category = self.request.query_params.get('category')
        listing_type = self.request.query_params.get('type')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category__slug=category)
        if listing_type:
            qs = qs.filter(listing_type=listing_type)
        return qs

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ItemCreateSerializer
        return ItemSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class ItemDetailAPI(generics.RetrieveUpdateDestroyAPIView):
    queryset = Item.objects.all().select_related('category', 'seller').prefetch_related('images')
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ItemCreateSerializer
        return ItemSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx

    def destroy(self, request, *args, **kwargs):
        item = self.get_object()
        if item.seller != request.user:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)


class CategoryListAPI(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = []


@api_view(['GET'])
def api_dashboard_stats(request):
    if not request.user.is_authenticated:
        return Response({'error': 'Not authenticated'}, status=401)
    user_items = Item.objects.filter(seller=request.user)
    return Response({
        'total_listings': user_items.count(),
        'active_listings': user_items.filter(status='active').count(),
        'sold_items': user_items.filter(status='sold').count(),
        'wishlist_count': WishList.objects.filter(user=request.user).count(),
        'total_views': sum(i.views for i in user_items),
    })
