from lxml import html as lxml_html

from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestWebsiteShopHeader(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        portal_group = cls.env.ref('base.group_portal')
        cls.family_user = cls.env['res.users'].create(
            {
                'name': 'Família Botiga',
                'login': 'familia.botiga@example.test',
                'email': 'familia.botiga@example.test',
                'password': 'test-password',
                'group_ids': [(6, 0, portal_group.ids)],
            }
        )

    def _require_website_sale(self):
        if not self.env['ir.module.module'].search_count(
            [('name', '=', 'website_sale'), ('state', '=', 'installed')]
        ):
            self.skipTest('website_sale is not installed')

    def test_anonymous_shop_header_has_cart_on_desktop_and_mobile(self):
        self._require_website_sale()
        response = self.url_open('/shop')
        self.assertEqual(response.status_code, 200)
        doc = lxml_html.fromstring(response.text)
        desktop_cart = doc.xpath(
            "//div[@id='o_main_nav']//li[contains(@class, 'o_wsale_my_cart')]/a[@href='/shop/cart']"
        )
        mobile_cart = doc.xpath(
            "//ul[contains(@class, 'o_header_mobile_buttons_wrap')]"
            "//li[contains(@class, 'o_wsale_my_cart')]/a[@href='/shop/cart']"
        )
        mobile_login = doc.xpath(
            "//ul[contains(@class, 'o_header_mobile_buttons_wrap')]"
            "//a[@href='/web/login' and @aria-label='Inicia sessió']"
        )
        self.assertTrue(desktop_cart, 'Desktop shop header must link to the cart')
        self.assertTrue(mobile_cart, 'Mobile shop header must link to the cart')
        self.assertTrue(mobile_login, 'Mobile shop header must link to sign in')

    def test_authenticated_shop_header_keeps_cart_and_profile_links(self):
        self._require_website_sale()
        self.authenticate('familia.botiga@example.test', 'test-password')
        response = self.url_open('/shop')
        self.assertEqual(response.status_code, 200)
        doc = lxml_html.fromstring(response.text)
        desktop_cart = doc.xpath(
            "//div[@id='o_main_nav']//li[contains(@class, 'o_wsale_my_cart')]/a[@href='/shop/cart']"
        )
        desktop_account = doc.xpath(
            "//div[@id='o_main_nav']//a[@href='/my/home' and normalize-space(.)='El meu compte']"
        )
        mobile_profile = doc.xpath(
            "//ul[contains(@class, 'o_header_mobile_buttons_wrap')]"
            "//a[@href='/my/home' and @aria-label='El meu compte']"
        )
        self.assertTrue(desktop_cart, 'Desktop shop header must link to the cart')
        self.assertTrue(desktop_account, 'Desktop shop header must link to the account')
        self.assertTrue(mobile_profile, 'Mobile shop header must link to the account')
