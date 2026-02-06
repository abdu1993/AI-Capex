'use client';

import React from 'react';

interface AlertBadgeProps {
  severity: string;
}

export default function AlertBadge({ severity }: AlertBadgeProps) {
  const cls = `badge-${severity}`;
  return (
    <span className={`${cls} text-xs font-medium px-2 py-0.5 rounded-full uppercase`}>
      {severity}
    </span>
  );
}
