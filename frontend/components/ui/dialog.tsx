"use client";

import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X } from "lucide-react";

export const Dialog = DialogPrimitive.Root;

export function DialogContent({
  children,
  title,
}: {
  children: React.ReactNode;
  title: string;
}) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className="dialog-overlay" />
      <DialogPrimitive.Content className="dialog-panel">
        <div className="max-h-[min(80dvh,40rem)] overflow-y-auto rounded-card border border-rule bg-card p-5 no-scrollbar">
          <div className="mb-4 flex items-center justify-between">
            <DialogPrimitive.Title className="text-[15px] font-medium text-ink">{title}</DialogPrimitive.Title>
            <DialogPrimitive.Close className="flex h-8 w-8 items-center justify-center rounded-pill bg-secondary text-mute transition-[color,background-color] duration-short ease-out hover:text-ink">
              <X size={16} />
            </DialogPrimitive.Close>
          </div>
          {children}
        </div>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}
