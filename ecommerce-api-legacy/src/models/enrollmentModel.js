const { db } = require('../config/database');

async function createCheckoutTransaction({ userId, courseId, amount, status }) {
    await db.runAsync('BEGIN TRANSACTION');
    try {
        const enrollmentResult = await db.runAsync(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
            [userId, courseId]
        );
        const enrollmentId = enrollmentResult.lastID;

        await db.runAsync(
            'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, amount, status]
        );

        await db.runAsync(
            "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
            [`Checkout curso ${courseId} por ${userId}`]
        );

        await db.runAsync('COMMIT');
        return enrollmentId;
    } catch (error) {
        await db.runAsync('ROLLBACK');
        throw error;
    }
}

module.exports = {
    createCheckoutTransaction,
};
