const userModel = require('../models/userModel');

async function deleteUser(req, res, next) {
    try {
        const userId = Number(req.params.id);
        if (!userId || Number.isNaN(userId)) {
            return res.status(400).json({ error: 'ID de usuário inválido' });
        }

        const existingUser = await userModel.findById(userId);
        if (!existingUser) {
            return res.status(404).json({ error: 'Usuário não encontrado' });
        }

        await userModel.deleteWithDependencies(userId);
        return res.status(200).json({
            msg: 'Usuário e registros dependentes removidos com sucesso',
            deleted_user_id: userId,
        });
    } catch (error) {
        return next(error);
    }
}

module.exports = {
    deleteUser,
};
