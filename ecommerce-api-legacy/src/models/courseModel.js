const { db } = require('../config/database');

async function findActiveById(courseId) {
    return db.getAsync(
        'SELECT id, title, price, active FROM courses WHERE id = ? AND active = 1',
        [courseId]
    );
}

async function findAll() {
    return db.allAsync('SELECT id, title, price, active FROM courses ORDER BY id ASC');
}

module.exports = {
    findActiveById,
    findAll,
};
