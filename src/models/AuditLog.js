const mongoose = require('mongoose');

/**
 * AuditLog captures every business-significant action in the system:
 * CRUD operations, approval actions, password changes and role changes.
 * Login/logout activity is tracked separately in LoginHistory, and raw
 * system-level events are tracked in SystemActivity.
 */
const auditLogSchema = new mongoose.Schema(
  {
    actor: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', required: true, index: true },
    actorRole: { type: String, required: true },
    action: {
      type: String,
      enum: [
        'CREATE',
        'READ',
        'UPDATE',
        'DELETE',
        'APPROVE',
        'REJECT',
        'PASSWORD_CHANGE',
        'ROLE_CHANGE',
      ],
      required: true,
      index: true,
    },
    module: { type: String, required: true, index: true }, // e.g. "Employee", "Leave", "Payroll"
    entityId: { type: mongoose.Schema.Types.ObjectId, default: null },
    before: { type: mongoose.Schema.Types.Mixed, default: null },
    after: { type: mongoose.Schema.Types.Mixed, default: null },
    ipAddress: { type: String, default: null },
    userAgent: { type: String, default: null },
    status: { type: String, enum: ['SUCCESS', 'FAILURE'], default: 'SUCCESS' },
    remarks: { type: String, default: '' },
  },
  { timestamps: true }
);

auditLogSchema.index({ module: 1, action: 1, createdAt: -1 });
auditLogSchema.index({ actor: 1, createdAt: -1 });

module.exports = mongoose.model('AuditLog', auditLogSchema);
