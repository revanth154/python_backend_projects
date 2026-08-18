const PerformanceReview = require('../../models/Performance');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/performance
 * Query params: cycle (e.g. "2026-H1"), defaults to the latest cycle found.
 */
async function getPerformanceDashboard(req, res) {
  const cycle = req.query.cycle || (await latestCycle());

  const [statusCounts, ratingAgg, topPerformers] = await Promise.all([
    PerformanceReview.aggregate([{ $match: { cycle } }, { $group: { _id: '$status', count: { $sum: 1 } } }]),
    PerformanceReview.aggregate([
      { $match: { cycle, rating: { $ne: null } } },
      { $group: { _id: null, avgRating: { $avg: '$rating' }, ratedCount: { $sum: 1 } } },
    ]),
    PerformanceReview.find({ cycle, rating: { $gte: 4 } })
      .sort({ rating: -1 })
      .limit(10)
      .populate('employee', 'firstName lastName department designation')
      .lean(),
  ]);

  const byStatus = {};
  statusCounts.forEach((s) => {
    byStatus[s._id] = s.count;
  });
  const totalReviews = Object.values(byStatus).reduce((a, b) => a + b, 0);
  const completed = byStatus.COMPLETED || 0;

  return success(res, {
    cycle,
    reviewProgress: {
      total: totalReviews,
      completed,
      inProgress: totalReviews - completed - (byStatus.NOT_STARTED || 0),
      notStarted: byStatus.NOT_STARTED || 0,
      completionRate: totalReviews ? Number(((completed / totalReviews) * 100).toFixed(2)) : 0,
    },
    averageRating: ratingAgg[0] ? Number(ratingAgg[0].avgRating.toFixed(2)) : null,
    topPerformers: topPerformers.map((r) => ({
      employee: r.employee ? `${r.employee.firstName} ${r.employee.lastName}` : null,
      department: r.employee?.department,
      designation: r.employee?.designation,
      rating: r.rating,
    })),
  });
}

async function latestCycle() {
  const latest = await PerformanceReview.findOne().sort({ createdAt: -1 }).select('cycle').lean();
  return latest?.cycle || null;
}

module.exports = { getPerformanceDashboard };
