const mongoose = require('mongoose');

const assetSchema = new mongoose.Schema(
  {
    assetTag: { type: String, required: true, unique: true },
    name: { type: String, required: true },
    category: { type: String, required: true, index: true },
    status: {
      type: String,
      enum: ['AVAILABLE', 'ASSIGNED', 'MAINTENANCE', 'RETIRED'],
      default: 'AVAILABLE',
      index: true,
    },
    assignedTo: { type: mongoose.Schema.Types.ObjectId, ref: 'Employee', default: null },
    assignedOn: { type: Date, default: null },
    purchaseDate: { type: Date, default: null },
  },
  { timestamps: true }
);

module.exports = mongoose.model('Asset', assetSchema);
