import re

from odoo.tests.common import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestAfaSentryWeb(HttpCase):
    def test_bootstrap_absent_without_dsn(self):
        self.env['ir.config_parameter'].sudo().set_param('afa_sentry_web.dsn', '')
        page = self.url_open('/web/login')
        self.assertEqual(page.status_code, 200)
        self.assertNotIn('afa-sentry-bootstrap', page.text)

    def test_bootstrap_present_and_configured_with_dsn(self):
        dsn = 'https://examplePublicKey@o0.ingest.sentry.io/0'
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('afa_sentry_web.dsn', dsn)
        params.set_param('afa_sentry_web.sdk_version', '10.27.0')
        params.set_param('afa_sentry_web.environment', 'ci')
        try:
            page = self.url_open('/web/login')
            self.assertEqual(page.status_code, 200)
            self.assertIn('afa-sentry-bootstrap', page.text)
            # Configuration reaches the page through data attributes (the SDK
            # URL is assembled at runtime), HTML-escaped by QWeb.
            self.assertIn(f'data-dsn="{dsn}"', page.text)
            self.assertIn('data-sdk="10.27.0"', page.text)
            self.assertIn('data-environment="ci"', page.text)
            self.assertIn('browser.sentry-cdn.com/', page.text)
            # Structural regression guard for issue #127 (the CDN bundle exposes
            # additional integrations only through Sentry.lazyLoadIntegration;
            # referencing them inside Sentry.init throws and kills init):
            # Sentry.init must contain no integrations at all...
            init_block = re.search(r'Sentry\.init\(\{.*?\}\);', page.text, re.DOTALL)
            self.assertIsNotNone(init_block, 'Sentry.init call not found')
            self.assertNotIn('captureConsoleIntegration', init_block.group(0))
            self.assertNotIn('integrations', init_block.group(0))
            # ...the console wiring must run after init, and a failed lazy chunk
            # must not surface as a new unhandled rejection.
            init_at = page.text.index('Sentry.init(')
            wire_at = page.text.index('wireConsoleCapture();')
            self.assertLess(init_at, wire_at)
            self.assertIn('lazyLoadIntegration', page.text)
            self.assertIn('addIntegration', page.text)
            then_call = re.search(
                r'lazyLoadIntegration\(.captureConsoleIntegration.\)\.then\(', page.text
            )
            self.assertIsNotNone(then_call, 'lazy captureConsoleIntegration wiring missing')
            lazy_block = page.text[then_call.start() : then_call.start() + 600]
            self.assertRegex(lazy_block, r'\.then\([\s\S]*?,\s*function\s*\(\s*\)')
            # Regression guard for the pre-SDK user ordering fix: the buffer is
            # flushed only after resolveUser() runs, and resolveUser falls back
            # to the inline __session_info__ so identity is present early.
            self.assertIn('__session_info__', page.text)
            resolve_at = page.text.index('var haveUser = resolveUser()')
            replay_at = page.text.index('for (var i = 0; i < early.length')
            self.assertLess(resolve_at, replay_at)
        finally:
            params.set_param('afa_sentry_web.dsn', '')
            params.set_param('afa_sentry_web.sdk_version', '')
            params.set_param('afa_sentry_web.environment', '')
