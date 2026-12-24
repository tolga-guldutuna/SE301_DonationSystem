import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Campaign, DonatorUser, ItemDonation, MoneyDonation, NGOUser


class DonationTests(TestCase):

    def setUp(self):
        self.ngo = self.create_ngo('ngo')
        self.other_ngo = self.create_ngo('other')
        self.donator = DonatorUser.objects.create(
            user=User.objects.create_user('donator', password='synthetic-pass'))
        today = datetime.date.today()
        self.campaign = Campaign.objects.create(
            creator=self.ngo, campaign_name='Books', campaign_type='Both', description='Synthetic',
            start_date=today - datetime.timedelta(5), end_date=today + datetime.timedelta(5))

    def create_ngo(self, name):
        return NGOUser.objects.create(
            user=User.objects.create_user(name, password='synthetic-pass'), org_name=name,
            description='Synthetic', org_phone_num='000', contact_mail='ngo@example.test',
            org_website_link='example.test')

    def form(self, **changes):
        data = {'campaign_name': 'Books', 'campaign_type': 'Both', 'description': 'Synthetic',
                'start_date': self.campaign.start_date, 'end_date': self.campaign.end_date}
        data.update(changes)
        return data

    def test_editing_updates_the_campaign_instead_of_adding_one(self):
        self.client.force_login(self.ngo.user)
        url = reverse('edit_my_campaign')
        page = self.client.post(url, {'pk': self.campaign.pk})
        self.assertContains(page, 'name="campaign_pk" value="%d"' % self.campaign.pk)

        response = self.client.post(url, self.form(campaign_pk=self.campaign.pk, campaign_name='New name'))

        self.assertRedirects(response, reverse('my_campaigns'))
        self.assertEqual(Campaign.objects.count(), 1)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.campaign_name, 'New name')

    def test_ngo_cannot_edit_the_campaign_of_another_ngo(self):
        self.client.force_login(self.other_ngo.user)
        url = reverse('edit_my_campaign')
        self.assertEqual(self.client.post(url, {'pk': self.campaign.pk}).status_code, 404)
        response = self.client.post(url, self.form(campaign_pk=self.campaign.pk, campaign_name='Taken'))
        self.assertEqual(response.status_code, 404)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.campaign_name, 'Books')

    def test_new_campaign_cannot_start_in_the_past_or_miss_a_date(self):
        self.client.force_login(self.ngo.user)
        url = reverse('create_campaign')
        self.assertEqual(self.client.post(url, self.form()).status_code, 200)
        self.assertEqual(self.client.post(url, self.form(start_date='')).status_code, 200)
        self.assertEqual(Campaign.objects.count(), 1)
        self.assertRedirects(
            self.client.post(url, self.form(start_date=datetime.date.today())), reverse('my_campaigns'))
        self.assertEqual(Campaign.objects.get(campaign_name='Books', start_date=datetime.date.today()).creator, self.ngo)

    def test_private_pages_ask_visitors_to_log_in(self):
        pages = [reverse(name) for name in (
            'view_profile', 'edit_profile', 'my_campaigns', 'create_campaign', 'edit_my_campaign',
            'view_received_donations', 'view_my_donations')]
        pages += [reverse(name, args=[1]) for name in ('money_donation', 'item_donation', 'ngo_money_donation')]
        for page in pages:
            self.assertRedirects(self.client.get(page), reverse('login') + '?next=' + page)

    def test_pages_of_the_other_role_are_forbidden(self):
        self.client.force_login(self.donator.user)
        self.assertEqual(self.client.get(reverse('create_campaign')).status_code, 403)
        self.client.force_login(self.ngo.user)
        self.assertEqual(self.client.get(reverse('money_donation', args=[self.campaign.pk])).status_code, 403)

    def test_donations_are_saved_for_the_logged_in_donator(self):
        self.client.force_login(self.donator.user)
        detail = reverse('view_campaign_detail', args=[self.campaign.pk])
        money = reverse('money_donation', args=[self.campaign.pk])
        self.assertEqual(self.client.post(money, {'amount': 0}).status_code, 200)
        self.assertRedirects(self.client.post(money, {'amount': 25}), detail)
        item = reverse('item_donation', args=[self.campaign.pk])
        self.assertRedirects(self.client.post(item, {'item_name': 'Pen', 'item_quantity': 3}), detail)

        donation = MoneyDonation.objects.get()
        self.assertEqual((donation.amount, donation.donator, donation.campaign), (25, self.donator, self.campaign))
        self.assertEqual(str(ItemDonation.objects.get().items.get()), 'Pen 3')
        self.assertEqual(self.client.get(reverse('view_my_donations')).status_code, 200)

    def test_invalid_profile_is_shown_again_and_nothing_is_saved(self):
        self.client.force_login(self.ngo.user)
        data = {'first_name': 'New', 'last_name': 'Name', 'email': 'new@example.test', 'org_name': '',
                'org_phone_num': '1', 'org_website_link': 'example.test',
                'contact_mail': 'ngo@example.test', 'description': 'Synthetic'}
        self.assertEqual(self.client.post(reverse('edit_profile'), data).status_code, 200)
        self.assertEqual(User.objects.get(pk=self.ngo.user.pk).first_name, '')
        self.assertRedirects(self.client.post(reverse('edit_profile'), dict(data, org_name='Renamed')),
                             reverse('view_profile'))
        self.assertEqual(NGOUser.objects.get(pk=self.ngo.pk).org_name, 'Renamed')

    def test_new_accounts_wait_for_activation(self):
        self.client.post(reverse('registerDonator'), {
            'username': 'new-donator', 'first_name': 'New', 'last_name': 'Donator',
            'email': 'new@example.test', 'password1': 'synthetic-pass-1', 'password2': 'synthetic-pass-1'})
        self.assertFalse(User.objects.get(username='new-donator').is_active)
        self.assertFalse(self.client.login(username='new-donator', password='synthetic-pass-1'))

    def test_public_pages(self):
        for page in (reverse('index'), reverse('view_campaigns'), reverse('view_ngos'), reverse('register'),
                     reverse('view_campaign_detail', args=[self.campaign.pk]),
                     reverse('view_ngo_detail', args=[self.ngo.pk])):
            self.assertEqual(self.client.get(page).status_code, 200)
        self.assertEqual(self.client.post(reverse('index'), {}).status_code, 200)
        self.assertEqual(self.client.get(reverse('view_campaign_detail', args=[999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('view_ngo_detail', args=[999])).status_code, 404)
