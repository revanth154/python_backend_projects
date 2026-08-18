const Employee = require('../../models/Employee');
const Attendance = require('../../models/Attendance');
const Payroll = require('../../models/Payroll');
const { LeaveRequest } = require('../../models/Leave');
const PerformanceReview = require('../../models/Performance');
const Asset = require('../../models/Asset');
const { Position } = require('../../models/Recruitment');

const { success } = require('../../utils/responseHandler');
const { streamReportPDF } = require('../../utils/exportPDF');
const { streamReportExcel } = require('../../utils/exportExcel');

/**
 * Builds the raw data set behind Company / Department / Executive reports.
 * `department` narrows every metric to a single department when provided.
 */
async function buildReportData(department) {
  const empFilter = department ? { department } : {};
  const now = new Date();
  const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);

  const [
    totalEmployees,
    activeEmployees,
    newJoiners,
    openPositions,
    pendingPayroll,
    pendingLeave,
    avgRatingAgg,
    assetCounts,
    attendanceCounts,
  ] = await Promise.all([
    Employee.countDocuments(empFilter),
    Employee.countDocuments({ ...empFilter, status: 'ACTIVE' }),
    Employee.countDocuments({ ...empFilter, dateOfJoining: { $gte: monthStart } }),
    Position.countDocuments({ status: 'OPEN', ...(department ? { department } : {}) }),
    Payroll.countDocuments({ status: 'PENDING', ...(department ? { department } : {}) }),
    LeaveRequest.countDocuments({ status: 'PENDING', ...(department ? { department } : {}) }),
    PerformanceReview.aggregate([
      { $match: { rating: { $ne: null }, ...(department ? { department } : {}) } },
      { $group: { _id: null, avgRating: { $avg: '$rating' } } },
    ]),
    Asset.aggregate([{ $group: { _id: '$status', count: { $sum: 1 } } }]),
    Attendance.aggregate([
      { $match: { date: { $gte: monthStart }, ...(department ? { department } : {}) } },
      { $group: { _id: '$status', count: { $sum: 1 } } },
    ]),
  ]);

  const assetsByStatus = {};
  assetCounts.forEach((a) => (assetsByStatus[a._id] = a.count));
  const attendanceByStatus = {};
  attendanceCounts.forEach((a) => (attendanceByStatus[a._id] = a.count));

  return {
    scope: department || 'COMPANY',
    generatedAt: now,
    headcount: { total: totalEmployees, active: activeEmployees, newJoinersThisMonth: newJoiners },
    recruitment: { openPositions },
    payroll: { pendingPayroll },
    leave: { pendingRequests: pendingLeave },
    performance: { averageRating: avgRatingAgg[0] ? Number(avgRatingAgg[0].avgRating.toFixed(2)) : null },
    assets: assetsByStatus,
    attendanceThisMonth: attendanceByStatus,
  };
}

/**
 * GET /api/v1/reports/company?format=json|pdf|excel
 */
async function getCompanyReport(req, res) {
  const data = await buildReportData(null);
  return respondWithReport(res, 'Company Dashboard Report', data, req.query.format);
}

/**
 * GET /api/v1/reports/department/:department?format=json|pdf|excel
 */
async function getDepartmentReport(req, res) {
  const data = await buildReportData(req.params.department);
  return respondWithReport(res, `Department Dashboard Report - ${req.params.department}`, data, req.query.format);
}

/**
 * GET /api/v1/reports/executive?format=json|pdf|excel
 * Executive report aggregates company-wide KPIs across every dashboard,
 * intended for leadership consumption (fewer, higher-level metrics).
 */
async function getExecutiveReport(req, res) {
  const data = await buildReportData(null);
  return respondWithReport(res, 'Executive Report', data, req.query.format);
}

function respondWithReport(res, title, data, format) {
  if (format === 'pdf') {
    return streamReportPDF(res, {
      title,
      generatedAt: data.generatedAt,
      sections: [
        {
          title: 'Headcount',
          rows: [
            ['Total Employees', data.headcount.total],
            ['Active Employees', data.headcount.active],
            ['New Joiners (This Month)', data.headcount.newJoinersThisMonth],
          ],
        },
        {
          title: 'Recruitment',
          rows: [['Open Positions', data.recruitment.openPositions]],
        },
        {
          title: 'Payroll',
          rows: [['Pending Payroll Records', data.payroll.pendingPayroll]],
        },
        {
          title: 'Leave',
          rows: [['Pending Requests', data.leave.pendingRequests]],
        },
        {
          title: 'Performance',
          rows: [['Average Rating', data.performance.averageRating ?? 'N/A']],
        },
        {
          title: 'Assets',
          rows: Object.entries(data.assets).map(([k, v]) => [k, v]),
        },
        {
          title: 'Attendance (This Month)',
          rows: Object.entries(data.attendanceThisMonth).map(([k, v]) => [k, v]),
        },
      ],
    });
  }

  if (format === 'excel') {
    return streamReportExcel(res, {
      title,
      sheets: [
        {
          name: 'Summary',
          columns: [
            { header: 'Metric', key: 'metric', width: 35 },
            { header: 'Value', key: 'value', width: 20 },
          ],
          rows: [
            { metric: 'Total Employees', value: data.headcount.total },
            { metric: 'Active Employees', value: data.headcount.active },
            { metric: 'New Joiners (This Month)', value: data.headcount.newJoinersThisMonth },
            { metric: 'Open Positions', value: data.recruitment.openPositions },
            { metric: 'Pending Payroll Records', value: data.payroll.pendingPayroll },
            { metric: 'Pending Leave Requests', value: data.leave.pendingRequests },
            { metric: 'Average Performance Rating', value: data.performance.averageRating ?? 'N/A' },
            ...Object.entries(data.assets).map(([k, v]) => ({ metric: `Assets - ${k}`, value: v })),
            ...Object.entries(data.attendanceThisMonth).map(([k, v]) => ({ metric: `Attendance - ${k}`, value: v })),
          ],
        },
      ],
    });
  }

  return success(res, { title, ...data });
}

module.exports = { getCompanyReport, getDepartmentReport, getExecutiveReport, buildReportData };
