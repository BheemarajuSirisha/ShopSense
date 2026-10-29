import React from 'react';

export default function Badge({ children, status, variant = 'default', size = 'md' }) {
  const normStatus = (status || children || '').toString().toLowerCase().trim();

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-[10px]',
    md: 'px-2.5 py-1 text-xs',
    lg: 'px-3 py-1.5 text-sm',
  };

  // Status mapping as specified in requirements:
  // Active/Delivered = green on light green
  // Pending/Processing = magenta on pink tint
  // Shipped = purple on lavender
  // Suspended/Cancelled = red on light red
  let colorClasses = 'bg-[#E0F7F8] text-[#52DEE5] border-[#BCEEF1]';
  let dotColor = 'bg-[#52DEE5]';

  if (normStatus === 'active' || normStatus === 'delivered' || normStatus === 'settled') {
    colorClasses = 'bg-emerald-50 text-emerald-700 border-emerald-200';
    dotColor = 'bg-emerald-500';
  } else if (normStatus === 'pending' || normStatus === 'processing') {
    colorClasses = 'bg-[#E0F7F8] text-[#52DEE5] border-[#BCEEF1]';
    dotColor = 'bg-[#52DEE5]';
  } else if (normStatus === 'shipped') {
    colorClasses = 'bg-[#E0F7F8] text-[#2BB8BF] border-[#BCEEF1]';
    dotColor = 'bg-[#2BB8BF]';
  } else if (normStatus === 'suspended' || normStatus === 'cancelled' || normStatus === 'canceled') {
    colorClasses = 'bg-red-50 text-red-700 border-red-200';
    dotColor = 'bg-red-500';
  } else if (normStatus.includes('low') || normStatus.includes('critical')) {
    colorClasses = 'bg-rose-50 text-rose-700 border-rose-200';
    dotColor = 'bg-rose-500 animate-pulse';
  } else if (variant === 'category') {
    colorClasses = 'bg-[#E0F7F8]/60 text-[#2BB8BF] border-[#BCEEF1] font-medium';
    dotColor = 'bg-[#52DEE5]';
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-semibold rounded-full border tracking-wide uppercase text-[10px] ${sizeClasses[size] || sizeClasses.md} ${colorClasses} shadow-2xs`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dotColor}`} />
      {children}
    </span>
  );
}
