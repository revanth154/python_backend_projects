const AuditLog = require('../models/AuditLog');

/**
 * Writes a single AuditLog entry. Called explicitly from controllers that
 * perform CRUD, approval, password-change or role-change actions, so each
 * entry can carry a meaningful before/after diff rather than a generic
 * request payload.
 *
 * Audit writes must never block or fail the primary request — logging
 * failures are caught and reported to SystemActivity instead of bubbling
 * up to the client.
 */
async function recordAudit({ req, action, module: moduleName, entityId, before = null, after = null, status = 'SUCCESS', remarks = '' }) {
  try {
    await AuditLog.create({
      actor: req.user?.id,
      actorRole: req.user?.role,
      action,
      module: moduleName,
      entityId,
      before,
      after,
      ipAddress: req.ip,
      userAgent: req.headers['user-agent'],
      status,
      remarks,
    });
  } catch (err) {
    // Avoid crashing the request pipeline on audit-write failure.
    const SystemActivity = require('../models/SystemActivity');
    SystemActivity.create({
      eventType: 'SYSTEM_ERROR',
      source: 'AuditLogger',
      description: `Failed to write audit log for action=${action} module=${moduleName}: ${err.message}`,
      severity: 'ERROR',
    }).catch(() => {
      // Last resort: nothing further to do if even this fails.
      console.error('[AuditLogger] Failed to persist fallback SystemActivity entry.');
    });
  }
}

/**
 * Express middleware that automatically logs generic CRUD activity based
 * on HTTP method, for routes that don't need a custom before/after diff.
 * Attach after the route handler has set res.locals.entityId (optional).
 */
function autoAuditCRUD(moduleName) {
  const methodToAction = { POST: 'CREATE', GET: 'READ', PUT: 'UPDATE', PATCH: 'UPDATE', DELETE: 'DELETE' };

  return (req, res, next) => {
    res.on('finish', () => {
      const action = methodToAction[req.method];
      if (!action || !req.user) return;
      if (res.statusCode >= 400) return; // only log successful operations automatically

      recordAudit({
        req,
        action,
        module: moduleName,
        entityId: res.locals.entityId || req.params.id || null,
        after: action === 'CREATE' || action === 'UPDATE' ? res.locals.responseBody : null,
      });
    });
    next();
  };
}

module.exports = { recordAudit, autoAuditCRUD };
