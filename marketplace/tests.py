from django.contrib.auth.models import User
import re

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from marketplace.models import Category, Item, Message, WishList


class AjaxFlowTests(TestCase):
    def setUp(self):
        self.seller = User.objects.create_user(username='seller', password='testpass123')
        self.buyer = User.objects.create_user(username='buyer', password='testpass123')
        self.category = Category.objects.create(name='Books & Notes', slug='books-notes', icon='📚')
        self.item = Item.objects.create(
            seller=self.seller,
            category=self.category,
            title='Operating Systems Notes',
            description='Printed notes in good condition for semester prep.',
            price=250,
            listing_type='sell',
            condition='good',
            status='active',
        )

    def test_toggle_wishlist_adds_then_removes_item(self):
        self.client.force_login(self.buyer)

        add_response = self.client.post(reverse('toggle_wishlist', args=[self.item.pk]))
        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(add_response.json()['status'], 'added')
        self.assertTrue(WishList.objects.filter(user=self.buyer, item=self.item).exists())

        remove_response = self.client.post(reverse('toggle_wishlist', args=[self.item.pk]))
        self.assertEqual(remove_response.status_code, 200)
        self.assertEqual(remove_response.json()['status'], 'removed')
        self.assertFalse(WishList.objects.filter(user=self.buyer, item=self.item).exists())

    def test_send_message_delivers_to_item_seller(self):
        self.client.force_login(self.buyer)

        response = self.client.post(
            reverse('send_message', args=[self.item.pk]),
            data='{"message":"Is this still available?"}',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'sent')
        self.assertTrue(
            Message.objects.filter(
                sender=self.buyer,
                receiver=self.seller,
                item=self.item,
                content='Is this still available?',
            ).exists()
        )

    def test_send_message_blocks_seller_messaging_themself(self):
        self.client.force_login(self.seller)

        response = self.client.post(
            reverse('send_message', args=[self.item.pk]),
            data='{"message":"Hello"}',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['error'], 'Cannot message yourself')

    def test_conversation_detail_marks_messages_read_and_allows_reply(self):
        incoming = Message.objects.create(
            sender=self.buyer,
            receiver=self.seller,
            item=self.item,
            content='Is this still available?',
        )
        self.client.force_login(self.seller)

        response = self.client.get(reverse('conversation_detail', args=[self.item.pk, self.buyer.username]))

        self.assertEqual(response.status_code, 200)
        incoming.refresh_from_db()
        self.assertTrue(incoming.is_read)

        reply_response = self.client.post(
            reverse('conversation_detail', args=[self.item.pk, self.buyer.username]),
            {'message': 'Yes, it is still available.'},
        )

        self.assertEqual(reply_response.status_code, 302)
        self.assertTrue(
            Message.objects.filter(
                sender=self.seller,
                receiver=self.buyer,
                item=self.item,
                content='Yes, it is still available.',
            ).exists()
        )

    def test_password_reset_request_sends_email_and_allows_password_change(self):
        self.seller.email = 'seller@example.com'
        self.seller.save(update_fields=['email'])

        response = self.client.post(reverse('password_reset'), {'email': self.seller.email})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertContains(response, 'Reset instructions are ready')

        match = re.search(r'/password-reset-confirm/([^/]+)/([^/\s]+)/', mail.outbox[0].body)
        self.assertIsNotNone(match)
        uidb64, token = match.groups()

        confirm_response = self.client.post(
            reverse('password_reset_confirm', args=[uidb64, token]),
            {
                'new_password1': 'NewSecurePass9!Q',
                'new_password2': 'NewSecurePass9!Q',
            },
        )

        self.assertEqual(confirm_response.status_code, 302)
        self.assertEqual(confirm_response.url, reverse('login'))
        self.assertTrue(self.client.login(username='seller', password='NewSecurePass9!Q'))
