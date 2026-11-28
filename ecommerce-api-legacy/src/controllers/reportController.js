const reportModel = require('../models/reportModel');

async function getFinancialReport(req, res, next) {
    try {
        const report = await reportModel.getFinancialReport();
        return res.status(200).json(report);
    } catch (error) {
        return next(error);
    }
}

module.exports = {
    getFinancialReport,
};
