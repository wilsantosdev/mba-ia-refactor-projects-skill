const { config } = require('../config/env');
const userModel = require('../models/userModel');
const courseModel = require('../models/courseModel');
const enrollmentModel = require('../models/enrollmentModel');

async function checkout(req, res, next) {
    try {
        const {
            usr: userName,
            eml: email,
            pwd: password,
            c_id: courseId,
            card: cardNumber,
        } = req.body || {};

        if (!userName || !email || !courseId || !cardNumber) {
            return res.status(400).json({ error: 'Bad Request' });
        }

        const course = await courseModel.findActiveById(courseId);
        if (!course) {
            return res.status(404).json({ error: 'Curso não encontrado' });
        }

        let user = await userModel.findByEmail(email);
        if (!user) {
            user = await userModel.create({
                name: userName,
                email,
                password: password || config.defaultFallbackPassword,
            });
        }

        const paymentStatus = String(cardNumber).startsWith(config.approvedCardPrefix)
            ? 'PAID'
            : 'DENIED';

        if (paymentStatus === 'DENIED') {
            return res.status(400).json({ error: 'Pagamento recusado' });
        }

        const enrollmentId = await enrollmentModel.createCheckoutTransaction({
            userId: user.id,
            courseId: course.id,
            amount: course.price,
            status: paymentStatus,
        });

        return res.status(200).json({
            msg: 'Sucesso',
            enrollment_id: enrollmentId,
        });
    } catch (error) {
        return next(error);
    }
}

module.exports = {
    checkout,
};
