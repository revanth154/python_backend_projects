const { Position, Candidate, Interview, Offer } = require('../../models/Recruitment');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/recruitment
 * Query params: department (optional)
 */
async function getRecruitmentDashboard(req, res) {
  const posMatch = { status: 'OPEN' };
  if (req.query.department) posMatch.department = req.query.department;

  const [openPositions, candidateCounts, interviewCounts, offerCounts] = await Promise.all([
    Position.countDocuments(posMatch),
    Candidate.aggregate([{ $group: { _id: '$stage', count: { $sum: 1 } } }]),
    Interview.aggregate([{ $group: { _id: '$status', count: { $sum: 1 } } }]),
    Offer.aggregate([{ $group: { _id: '$status', count: { $sum: 1 } } }]),
  ]);

  const candidatesByStage = toCountMap(candidateCounts);
  const interviewsByStatus = toCountMap(interviewCounts);
  const offersByStatus = toCountMap(offerCounts);
  const totalCandidates = Object.values(candidatesByStage).reduce((a, b) => a + b, 0);

  return success(res, {
    openPositions,
    candidates: { total: totalCandidates, byStage: candidatesByStage },
    interviews: {
      scheduled: interviewsByStatus.SCHEDULED || 0,
      completed: interviewsByStatus.COMPLETED || 0,
      cancelled: interviewsByStatus.CANCELLED || 0,
      noShow: interviewsByStatus.NO_SHOW || 0,
    },
    offers: {
      drafted: offersByStatus.DRAFTED || 0,
      sent: offersByStatus.SENT || 0,
      accepted: offersByStatus.ACCEPTED || 0,
      declined: offersByStatus.DECLINED || 0,
      withdrawn: offersByStatus.WITHDRAWN || 0,
    },
  });
}

function toCountMap(aggResult) {
  const map = {};
  aggResult.forEach((r) => {
    map[r._id] = r.count;
  });
  return map;
}

module.exports = { getRecruitmentDashboard };
