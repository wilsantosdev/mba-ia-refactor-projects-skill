const sqlite3 = require('sqlite3').verbose();
const crypto = require('crypto');
const { config } = require('./env');

function hashPassword(password) {
    const salt = crypto.randomBytes(16).toString('hex');
    const derived = crypto.scryptSync(String(password), salt, 64).toString('hex');
    return `${salt}:${derived}`;
}

class Database {
    constructor(dbPath = config.dbPath) {
        this.rawDb = new sqlite3.Database(dbPath);
    }

    runAsync(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.rawDb.run(sql, params, function onRun(err) {
                if (err) {
                    return reject(err);
                }
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    getAsync(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.rawDb.get(sql, params, (err, row) => {
                if (err) {
                    return reject(err);
                }
                return resolve(row || null);
            });
        });
    }

    allAsync(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.rawDb.all(sql, params, (err, rows) => {
                if (err) {
                    return reject(err);
                }
                return resolve(rows || []);
            });
        });
    }

    async initDb() {
        await this.runAsync('PRAGMA foreign_keys = ON');
        await this.runAsync('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, pass TEXT NOT NULL)');
        await this.runAsync('CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT NOT NULL, price REAL NOT NULL, active INTEGER DEFAULT 1)');
        await this.runAsync('CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, course_id INTEGER NOT NULL)');
        await this.runAsync('CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER NOT NULL, amount REAL NOT NULL, status TEXT NOT NULL)');
        await this.runAsync('CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT NOT NULL, created_at DATETIME)');

        const existingCourses = await this.getAsync('SELECT COUNT(*) AS count FROM courses');
        if (!existingCourses || existingCourses.count === 0) {
            const seededHash = hashPassword('123');
            await this.runAsync(
                'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
                ['Leonan', 'leonan@fullcycle.com.br', seededHash]
            );
            await this.runAsync(
                "INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)"
            );
            await this.runAsync(
                'INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)'
            );
            await this.runAsync(
                "INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')"
            );
        }
    }
}

const db = new Database();

module.exports = { db, Database, hashPassword };
