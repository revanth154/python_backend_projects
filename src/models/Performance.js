const mongoose = require('mongoose');

const performanceReviewSchema = new mongoose.Schema(
  {
    employee: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', required: true, index: true },
    cycle: { type: String, required: true, index: true }, // e.g. "2026-H1"
    status: {
      type: String,
      enum: ['NOT_STARTED', 'SELF_REVIEW', 'MANAGER_REVIEW', 'CALIBRATION', 'COMPLETED'],
      default: 'NOT_STARTED',
      index: true,
    },
    rating: { type: Number, min: 1, max: 5, default: null },
    department: { type: String, index: true },
    completedAt: { type: Date, default: null },
  },
  { timestamps: true }
);

performanceReviewSchema.index({ cycle: 1, status: 1 });

module.exports = mongoose.model('PerformanceReview', performanceReviewSchema);
