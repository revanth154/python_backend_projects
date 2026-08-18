const mongoose = require('mongoose');

/**
 * LoginHistory tracks every login and logout event per user, including
 * failed login attempts, for security review and session auditing.
 */
const loginHistorySchema = new mongoose.Schema(
  {
    user: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', required: true, index: true },
    event: { type: String, enum: ['LOGIN', 'LOGOUT', 'LOGIN_FAILED'], required: true, index: true },
    ipAddress: { type: String, default: null },
    userAgent: { type: String, default: null },
    sessionId: { type: String, default: null },
    reason: { type: String, default: null }, // populated for LOGIN_FAILED
  },
  { timestamps: true }
);

loginHistorySchema.index({ user: 1, createdAt: -1 });
loginHistorySchema.index({ event: 1, createdAt: -1 });

module.exports = mongoose.model('LoginHistory', loginHistorySchema);
