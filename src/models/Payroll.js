const mongoose = require('mongoose');

const payrollSchema = new mongoose.Schema(
  {
    employee: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', required: true, index: true },
    payPeriod: { type: String, required: true, index: true }, // e.g. "2026-08"
    department: { type: String, index: true },
    grossSalary: { type: Number, required: true },
    deductions: { type: Number, default: 0 },
    netSalary: { type: Number, required: true },
    status: {
      type: String,
      enum: ['PENDING', 'PROCESSING', 'PAID', 'FAILED'],
      default: 'PENDING',
      index: true,
    },
    processedAt: { type: Date, default: null },
  },
  { timestamps: true }
);

payrollSchema.index({ payPeriod: 1, status: 1 });

module.exports = mongoose.model('Payroll', payrollSchema);
