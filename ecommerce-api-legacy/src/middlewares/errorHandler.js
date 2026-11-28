function errorHandler(err, req, res, next) {
    if (res.headersSent) {
        return next(err);
    }
    const statusCode = err.statusCode || 500;
    const message = err.expose ? err.message : 'Erro interno do servidor';
    return res.status(statusCode).json({
        error: message,
    });
}

module.exports = {
    errorHandler,
};
