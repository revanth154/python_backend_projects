const mongoose = require('mongoose');

const employeeSchema = new mongoose.Schema(
  {
    employeeId: { type: String, required: true, unique: true },
    firstName: { type: String, required: true },
    lastName: { type: String, required: true },
    email: { type: String, required: true, unique: true },
    department: { type: String, required: true, index: true },
    designation: { type: String, required: true },
    dateOfJoining: { type: Date, required: true },
    dateOfResignation: { type: Date, default: null },
    status: {
      type: String,
      enum: ['ACTIVE', 'RESIGNED', 'TERMINATED', 'ON_NOTICE'],
      default: 'ACTIVE',
      index: true,
    },
    reportingManager: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', default: null },
  },
  { timestamps: true }
);

employeeSchema.index({ status: 1, department: 1 });
employeeSchema.index({ dateOfJoining: 1 });
employeeSchema.index({ dateOfResignation: 1 });

module.exports = mongoose.model('Employee', employeeSchema);
