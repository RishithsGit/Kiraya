from django.core.management.base import BaseCommand
from django.db import transaction

from marketplace.models import Category, Item


CANONICAL_CATEGORIES = {
    'books': ('Books & Notes', 'books-notes', '📚'),
    'electronics': ('Electronics', 'electronics', '💻'),
    'furniture': ('Furniture', 'furniture', '🪑'),
    'clothing': ('Clothing', 'clothing', '👕'),
    'sports': ('Sports & Fitness', 'sports-fitness', '⚽'),
    'kitchen': ('Kitchenware', 'kitchenware', '🍳'),
    'stationery': ('Stationery', 'stationery', '✏️'),
    'cycles': ('Cycles & Transport', 'cycles-transport', '🚲'),
    'instruments': ('Instruments', 'instruments', '🎸'),
    'other': ('Other', 'other', '📦'),
}


class Command(BaseCommand):
    help = 'Clean malformed category records and normalize placeholder icons.'

    def handle(self, *args, **options):
        with transaction.atomic():
            self._ensure_canonical_categories()
            merged_count = self._merge_malformed_categories()
            normalized_count = self._normalize_icons()

        self.stdout.write(
            self.style.SUCCESS(
                f'Normalized {normalized_count} categories and merged {merged_count} malformed categories.'
            )
        )

    def _ensure_canonical_categories(self):
        for name, slug, icon in CANONICAL_CATEGORIES.values():
            Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon},
            )

    def _merge_malformed_categories(self):
        merged_count = 0
        for category in Category.objects.all():
            if not self._is_malformed(category):
                continue

            target = self._match_canonical_category(category)
            if target is None or target.pk == category.pk:
                continue

            Item.objects.filter(category=category).update(category=target)
            category.delete()
            merged_count += 1
        return merged_count

    def _normalize_icons(self):
        normalized_count = 0
        for category in Category.objects.all():
            target = self._match_canonical_category(category)
            if target and category.icon != target.icon and self._looks_like_placeholder_icon(category.icon):
                category.icon = target.icon
                category.save(update_fields=['icon'])
                normalized_count += 1
        return normalized_count

    def _match_canonical_category(self, category):
        normalized_name = category.name.lower()
        normalized_slug = category.slug.lower()
        for key, (_, slug, _) in CANONICAL_CATEGORIES.items():
            if key in normalized_name or normalized_slug == slug or normalized_slug.startswith(key):
                return Category.objects.filter(slug=slug).first()
        return None

    def _is_malformed(self, category):
        return self._looks_like_placeholder_icon(category.icon) or any(ch.isdigit() for ch in category.slug)

    @staticmethod
    def _looks_like_placeholder_icon(icon):
        return not icon or icon == '??'
