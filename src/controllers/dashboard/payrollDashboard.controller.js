const Payroll = require('../../models/Payroll');
const { success } = require('../../utils/responseHandler');

/**
 * GET /api/v1/dashboard/payroll
 * Query params: payPeriod (e.g. "2026-08"), defaults to current month.
 */
async function getPayrollDashboard(req, res) {
  const payPeriod = req.query.payPeriod || defaultPayPeriod();

  const [costAgg, pendingCount, distribution] = await Promise.all([
    Payroll.aggregate([
      { $match: { payPeriod } },
      { $group: { _id: null, totalGross: { $sum: '$grossSalary' }, totalNet: { $sum: '$netSalary' }, totalDeductions: { $sum: '$deductions' } } },
    ]),
    Payroll.countDocuments({ payPeriod, status: 'PENDING' }),
    Payroll.aggregate([
      { $match: { payPeriod } },
      { $group: { _id: '$department', totalNet: { $sum: '$netSalary' }, headcount: { $sum: 1 } } },
      { $sort: { totalNet: -1 } },
    ]),
  ]);

  const cost = costAgg[0] || { totalGross: 0, totalNet: 0, totalDeductions: 0 };

  return success(res, {
    payPeriod,
    payrollCost: {
      gross: cost.totalGross,
      net: cost.totalNet,
      deductions: cost.totalDeductions,
    },
    pendingPayroll: pendingCount,
    salaryDistribution: distribution.map((d) => ({
      department: d._id,
      totalNet: d.totalNet,
      headcount: d.headcount,
    })),
  });
}

function defaultPayPeriod() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
}

module.exports = { getPayrollDashboard };
