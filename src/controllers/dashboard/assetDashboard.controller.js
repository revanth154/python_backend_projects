const Asset = require('../../models/Asset');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/asset
 * Query params: category (optional)
 */
async function getAssetDashboard(req, res) {
  const match = {};
  if (req.query.category) match.category = req.query.category;

  const counts = await Asset.aggregate([{ $match: match }, { $group: { _id: '$status', count: { $sum: 1 } } }]);

  const byStatus = { AVAILABLE: 0, ASSIGNED: 0, MAINTENANCE: 0, RETIRED: 0 };
  counts.forEach((c) => {
    byStatus[c._id] = c.count;
  });

  return success(res, {
    availableAssets: byStatus.AVAILABLE,
    assignedAssets: byStatus.ASSIGNED,
    maintenanceAssets: byStatus.MAINTENANCE,
    retiredAssets: byStatus.RETIRED,
    total: Object.values(byStatus).reduce((a, b) => a + b, 0),
  });
}

module.exports = { getAssetDashboard };
