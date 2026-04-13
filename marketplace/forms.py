from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import Item, UserProfile


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_file_clean(item, initial) for item in data if item]
        if not data:
            return []
        return [single_file_clean(data, initial)]


class SecureRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'autocomplete': 'given-name'}))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={'autocomplete': 'family-name'}))
    accept_terms = forms.BooleanField(required=True, label="I accept the Terms of Service and Privacy Policy")

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'autocomplete': 'username'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if field.widget.attrs.get('class'):
                field.widget.attrs['class'] += ' form-control'
            else:
                field.widget.attrs['class'] = 'form-control'

        self.fields['password1'].help_text = 'Use at least 8 characters. Avoid something too common or too close to your name/email.'
        self.fields['password2'].help_text = 'Enter the same password again to confirm it.'

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("This username is already taken.")
        if len(username) < 3:
            raise ValidationError("Username must be at least 3 characters long.")
        if not username.replace('_', '').replace('-', '').isalnum():
            raise ValidationError("Username can only contain letters, numbers, underscores, and hyphens.")
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
        return user


class SecureLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'autocomplete': 'username', 'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'class': 'form-control'}))
    remember_me = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove default help texts
        self.fields['username'].help_text = None
        self.fields['password'].help_text = None


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()

    class Meta:
        model = UserProfile
        fields = ['phone', 'hostel', 'bio', 'avatar']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial = self.user.last_name
            self.fields['email'].initial = self.user.email
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'


class ItemForm(forms.ModelForm):
    images = MultipleFileField(required=False)
    cover_image_index = forms.IntegerField(required=False, min_value=0, widget=forms.HiddenInput())
    remove_image_ids = forms.CharField(required=False, widget=forms.HiddenInput())

    def __init__(self, *args, **kwargs):
        include_status = kwargs.pop('include_status', False)
        super().__init__(*args, **kwargs)
        if not include_status:
            self.fields.pop('status', None)

        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        self.fields['description'].widget.attrs['rows'] = 4
        self.fields['image'].widget.attrs['class'] = 'form-control'
        self.fields['price'].widget.attrs['min'] = '0'
        self.fields['price'].widget.attrs['step'] = '0.01'
        self.fields['category'].required = False
        self.fields['images'].widget.attrs.update({
            'class': 'form-control',
            'accept': 'image/png,image/jpeg,image/webp,image/gif',
        })

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()
        if len(title) < 3:
            raise ValidationError('Title must be at least 3 characters long.')
        return title

    def clean_description(self):
        description = (self.cleaned_data.get('description') or '').strip()
        if len(description) < 10:
            raise ValidationError('Description must be at least 10 characters long.')
        return description

    def clean(self):
        cleaned_data = super().clean()
        listing_type = cleaned_data.get('listing_type')
        price = cleaned_data.get('price')
        uploaded_images = cleaned_data.get('images', [])
        remove_image_ids = cleaned_data.get('remove_image_ids', '')
        remove_ids = [value for value in remove_image_ids.split(',') if value.strip()]
        existing_count = self.instance.images.count() if self.instance.pk else 0

        if price is not None and price < 0:
            self.add_error('price', 'Price cannot be negative.')

        if listing_type == 'free':
            cleaned_data['price'] = 0
        elif price in (None, ''):
            self.add_error('price', 'Please enter a price for this listing.')

        total_images = existing_count - len(remove_ids) + len(uploaded_images)
        if total_images <= 0 and not self.instance.image:
            self.add_error('images', 'Please upload at least one product image.')
        if total_images > 6:
            self.add_error('images', 'You can upload up to 6 images per listing.')

        cover_index = cleaned_data.get('cover_image_index')
        if cover_index is not None and cover_index >= total_images:
            self.add_error('images', 'Please choose a valid cover image.')

        for image in uploaded_images:
            if image.size > 5 * 1024 * 1024:
                self.add_error('images', f'{image.name} is larger than 5 MB.')
            content_type = getattr(image, 'content_type', '')
            if content_type and not content_type.startswith('image/'):
                self.add_error('images', f'{image.name} is not a supported image file.')

        return cleaned_data

    class Meta:
        model = Item
        fields = ['title', 'description', 'price', 'listing_type', 'condition', 'category', 'location', 'image', 'status']
