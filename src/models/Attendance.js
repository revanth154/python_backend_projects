const mongoose = require('mongoose');

const attendanceSchema = new mongoose.Schema(
  {
    employee: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', required: true, index: true },
    date: { type: Date, required: true, index: true },
    status: {
      type: String,
      enum: ['PRESENT', 'ABSENT', 'LEAVE', 'WFH', 'HALF_DAY'],
      required: true,
      index: true,
    },
    checkIn: { type: Date, default: null },
    checkOut: { type: Date, default: null },
    department: { type: String, index: true },
  },
  { timestamps: true }
);

attendanceSchema.index({ date: 1, status: 1 });
attendanceSchema.index({ employee: 1, date: 1 }, { unique: true });

module.exports = mongoose.model('Attendance', attendanceSchema);
