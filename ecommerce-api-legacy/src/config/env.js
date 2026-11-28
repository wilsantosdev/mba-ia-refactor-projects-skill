const config = {
    port: Number(process.env.PORT || 3000),
    dbPath: process.env.DB_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || 'pk_test_configured_via_env',
    smtpUser: process.env.SMTP_USER || 'no-reply@fullcycle.com.br',
    approvedCardPrefix: process.env.APPROVED_CARD_PREFIX || '4',
    defaultFallbackPassword: process.env.DEFAULT_FALLBACK_PASSWORD || '123456',
};

module.exports = { config };
