const { db, hashPassword } = require('../config/database');

async function findByEmail(email) {
    return db.getAsync('SELECT id, name, email FROM users WHERE email = ?', [email]);
}

async function findById(id) {
    return db.getAsync('SELECT id, name, email FROM users WHERE id = ?', [id]);
}

async function create({ name, email, password }) {
    const passwordHash = hashPassword(password);
    const result = await db.runAsync(
        'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, passwordHash]
    );
    return {
        id: result.lastID,
        name,
        email,
    };
}

async function deleteWithDependencies(userId) {
    await db.runAsync('BEGIN TRANSACTION');
    try {
        await db.runAsync(
            'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
            [userId]
        );
        await db.runAsync('DELETE FROM enrollments WHERE user_id = ?', [userId]);
        const result = await db.runAsync('DELETE FROM users WHERE id = ?', [userId]);
        await db.runAsync('COMMIT');
        return result.changes > 0;
    } catch (error) {
        await db.runAsync('ROLLBACK');
        throw error;
    }
}

module.exports = {
    findByEmail,
    findById,
    create,
    deleteWithDependencies,
};
