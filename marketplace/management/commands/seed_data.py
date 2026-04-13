from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from marketplace.models import Category, Item, UserProfile


CATEGORIES = [
    ('Books & Notes', 'books-notes', '📚'),
    ('Electronics', 'electronics', '💻'),
    ('Furniture', 'furniture', '🪑'),
    ('Clothing', 'clothing', '👕'),
    ('Sports & Fitness', 'sports-fitness', '⚽'),
    ('Kitchenware', 'kitchenware', '🍳'),
    ('Stationery', 'stationery', '✏️'),
    ('Cycles & Transport', 'cycles-transport', '🚲'),
    ('Instruments', 'instruments', '🎸'),
    ('Other', 'other', '📦'),
]

SAMPLE_ITEMS = [
    ('Engineering Mathematics Textbook', 'Engineering Mathematics by Erwin Kreyszig, 10th edition. Good condition, minimal highlighting.', 250, 'sell', 'good', 'books-notes', 'A Block'),
    ('HP Laptop 15s', 'HP 15s, i5 10th gen, 8GB RAM, 512GB SSD. Selling as upgrading. Comes with charger and bag.', 28000, 'sell', 'like_new', 'electronics', 'C Block'),
    ('Study Table with Chair', 'Wooden study table 4x2 ft with cushioned chair. Good condition. Vacating hostel.', 1800, 'sell', 'good', 'furniture', 'D Block'),
    ('Cycle - Hero Sprint', 'Hero Sprint 21-speed gear cycle. Serviced last month. Perfect for campus commute.', 2500, 'sell', 'good', 'cycles-transport', 'Main Gate Area'),
    ('Physics Lab Coat', 'White lab coat, size M. Used twice. Clean.', 0, 'free', 'like_new', 'clothing', 'Lab Block'),
    ('Casio Scientific Calculator', 'Casio FX-991ES Plus. Works perfectly.', 400, 'sell', 'good', 'stationery', 'B Block'),
    ('Mini Refrigerator', '50L mini fridge, works perfectly. Selling end of semester.', 3500, 'sell', 'good', 'kitchenware', 'E Block'),
    ('Guitar - Yamaha F310', 'Yamaha F310 acoustic guitar. Comes with strap and picks. Great for beginners.', 3000, 'rent', 'good', 'instruments', 'Music Room Hostel'),
]


class Command(BaseCommand):
    help = 'Seed the database with sample categories and items'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding categories...')
        cat_map = {}
        for name, slug, icon in CATEGORIES:
            cat, _ = Category.objects.get_or_create(slug=slug, defaults={'name': name, 'icon': icon})
            cat_map[slug] = cat
        self.stdout.write(self.style.SUCCESS(f'  OK {len(CATEGORIES)} categories'))

        if not User.objects.filter(username='demo').exists():
            user = User.objects.create_user(
                username='demo',
                password='kiraya123',
                email='demo@kiraya.edu',
                first_name='Demo',
                last_name='Student',
            )
            UserProfile.objects.get_or_create(user=user, defaults={'hostel': 'A Block', 'bio': 'Demo account for Kiraya.'})
            self.stdout.write(self.style.SUCCESS('  OK Demo user: demo / kiraya123'))
        else:
            user = User.objects.get(username='demo')

        self.stdout.write('Seeding items...')
        for title, desc, price, ltype, cond, cat_slug, loc in SAMPLE_ITEMS:
            if not Item.objects.filter(title=title).exists():
                Item.objects.create(
                    title=title,
                    description=desc,
                    price=price,
                    listing_type=ltype,
                    condition=cond,
                    category=cat_map.get(cat_slug),
                    seller=user,
                    location=loc,
                    status='active',
                )
        self.stdout.write(self.style.SUCCESS(f'  OK {len(SAMPLE_ITEMS)} sample items'))
        self.stdout.write(self.style.SUCCESS('\nKiraya seed data loaded successfully.'))
        self.stdout.write('   Login: demo / kiraya123')
