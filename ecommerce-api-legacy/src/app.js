const express = require('express');
const { config } = require('./config/env');
const { db } = require('./config/database');
const routes = require('./views/routes');
const { errorHandler } = require('./middlewares/errorHandler');

function createApp() {
    const app = express();
    app.use(express.json());
    app.use(routes);
    app.use(errorHandler);
    return app;
}

const app = createApp();
const readyPromise = db.initDb();

if (require.main === module) {
    readyPromise
        .then(() => {
            app.listen(config.port, () => {
                console.log(`LMS API (MVC) rodando na porta ${config.port}...`);
            });
        })
        .catch((err) => {
            console.error('Falha ao inicializar o banco de dados:', err);
            process.exit(1);
        });
}

module.exports = { app, createApp, readyPromise };
