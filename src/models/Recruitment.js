const mongoose = require('mongoose');

const positionSchema = new mongoose.Schema(
  {
    title: { type: String, required: true },
    department: { type: String, required: true, index: true },
    status: { type: String, enum: ['OPEN', 'ON_HOLD', 'CLOSED'], default: 'OPEN', index: true },
    openedOn: { type: Date, default: Date.now },
    closedOn: { type: Date, default: null },
  },
  { timestamps: true }
);

const candidateSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    position: { type: mongoose.Schema.Types.ObjectId, ref: 'Position', required: true, index: true },
    stage: {
      type: String,
      enum: ['APPLIED', 'SCREENING', 'INTERVIEW', 'OFFER', 'HIRED', 'REJECTED'],
      default: 'APPLIED',
      index: true,
    },
    appliedOn: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

const interviewSchema = new mongoose.Schema(
  {
    candidate: { type: mongoose.Schema.Types.ObjectId, ref: 'Candidate', required: true, index: true },
    scheduledAt: { type: Date, required: true },
    status: {
      type: String,
      enum: ['SCHEDULED', 'COMPLETED', 'CANCELLED', 'NO_SHOW'],
      default: 'SCHEDULED',
      index: true,
    },
    result: { type: String, enum: ['PENDING', 'SELECTED', 'REJECTED'], default: 'PENDING' },
  },
  { timestamps: true }
);

const offerSchema = new mongoose.Schema(
  {
    candidate: { type: mongoose.Schema.Types.ObjectId, ref: 'Candidate', required: true, index: true },
    ctc: { type: Number, required: true },
    status: {
      type: String,
      enum: ['DRAFTED', 'SENT', 'ACCEPTED', 'DECLINED', 'WITHDRAWN'],
      default: 'DRAFTED',
      index: true,
    },
    sentOn: { type: Date, default: null },
  },
  { timestamps: true }
);

const Position = mongoose.model('Position', positionSchema);
const Candidate = mongoose.model('Candidate', candidateSchema);
const Interview = mongoose.model('Interview', interviewSchema);
const Offer = mongoose.model('Offer', offerSchema);

module.exports = { Position, Candidate, Interview, Offer };
