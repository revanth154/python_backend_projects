const mongoose = require('mongoose');

/**
 * SystemActivity records lower-level/system-generated events (background
 * jobs, integration syncs, scheduled tasks, errors) that are useful for
 * operational monitoring but are distinct from user-driven AuditLog entries.
 */
const systemActivitySchema = new mongoose.Schema(
  {
    eventType: {
      type: String,
      enum: ['JOB_RUN', 'INTEGRATION_SYNC', 'SCHEDULED_TASK', 'SYSTEM_ERROR', 'CONFIG_CHANGE'],
      required: true,
      index: true,
    },
    source: { type: String, required: true }, // e.g. "PayrollCronJob", "SlackIntegration"
    description: { type: String, required: true },
    severity: {
      type: String,
      enum: ['INFO', 'WARNING', 'ERROR', 'CRITICAL'],
      default: 'INFO',
      index: true,
    },
    metadata: { type: mongoose.Schema.Types.Mixed, default: {} },
  },
  { timestamps: true }
);

systemActivitySchema.index({ eventType: 1, severity: 1, createdAt: -1 });

module.exports = mongoose.model('SystemActivity', systemActivitySchema);
