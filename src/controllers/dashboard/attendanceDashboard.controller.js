const Attendance = require('../../models/Attendance');
const { success } = require('../../utils/responseHandler');
const { resolveDateRange } = require('./employeeDashboard.controller');

/**
 * GET /api/v1/dashboard/attendance
 * Query params: from, to, department (optional)
 */
async function getAttendanceDashboard(req, res) {
  const { from, to } = resolveDateRange(req.query);
  const match = { date: { $gte: from, $lte: to } };
  if (req.query.department) match.department = req.query.department;

  const counts = await Attendance.aggregate([
    { $match: match },
    { $group: { _id: '$status', count: { $sum: 1 } } },
  ]);

  const byStatus = { PRESENT: 0, ABSENT: 0, LEAVE: 0, WFH: 0, HALF_DAY: 0 };
  counts.forEach((c) => {
    byStatus[c._id] = c.count;
  });

  const total = Object.values(byStatus).reduce((a, b) => a + b, 0);

  return success(res, {
    present: byStatus.PRESENT,
    absent: byStatus.ABSENT,
    leave: byStatus.LEAVE,
    wfh: byStatus.WFH,
    halfDay: byStatus.HALF_DAY,
    total,
    attendanceRate: total ? Number((((byStatus.PRESENT + byStatus.WFH) / total) * 100).toFixed(2)) : 0,
    period: { from, to },
  });
}

module.exports = { getAttendanceDashboard };
