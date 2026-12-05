"use client";

/**
 * Diálogos (Radix) e painéis que sobem de baixo (Vaul) com as regras de segurança do AEGIS:
 * todo diálogo tem “Sair rápido” dentro (fora dele a página fica inerte enquanto está aberto),
 * e a tecla Esc continua sendo a saída rápida global (o ouvinte da janela não é interrompido).
 */

import type { ReactNode } from "react";
import { Dialog } from "radix-ui";
import { Drawer } from "vaul";
import { quickExit } from "@/lib/safety";

function ExitInside() {
  return (
    <button type="button" className="btn exit small-btn" onClick={() => quickExit()}>
      Sair rápido
    </button>
  );
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  children,
  confirmLabel,
  cancelLabel = "Voltar",
  tone = "primary",
  onConfirm,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  children: ReactNode;
  confirmLabel: string;
  cancelLabel?: string;
  tone?: "primary" | "danger";
  onConfirm: () => void;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="ui-overlay" />
        <Dialog.Content className="ui-dialog">
          <div className="row between" style={{ alignItems: "flex-start", gap: "0.6rem" }}>
            <Dialog.Title className="ui-dialog-title">{title}</Dialog.Title>
            <ExitInside />
          </div>
          <Dialog.Description asChild>
            <div className="ui-dialog-body">{children}</div>
          </Dialog.Description>
          <div className="ui-dialog-actions">
            <Dialog.Close asChild>
              <button type="button" className="btn secondary">
                {cancelLabel}
              </button>
            </Dialog.Close>
            <button
              type="button"
              className={`btn ${tone === "danger" ? "danger" : "primary"}`}
              onClick={() => {
                onOpenChange(false);
                onConfirm();
              }}
            >
              {confirmLabel}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

/** Painel inferior (bom no celular, arrastável) para detalhes: serviço do mapa, mito, registro. */
export function Sheet({
  open,
  onOpenChange,
  title,
  description,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  children: ReactNode;
}) {
  return (
    <Drawer.Root open={open} onOpenChange={onOpenChange}>
      <Drawer.Portal>
        <Drawer.Overlay className="ui-overlay" />
        <Drawer.Content className="ui-sheet">
          <Drawer.Handle className="ui-sheet-handle" />
          <div className="ui-sheet-inner">
            <div className="row between" style={{ alignItems: "flex-start", gap: "0.6rem" }}>
              <Drawer.Title className="ui-dialog-title">{title}</Drawer.Title>
              <div className="row" style={{ gap: "0.4rem" }}>
                <ExitInside />
                <Drawer.Close asChild>
                  <button type="button" className="btn ghost small-btn">
                    Fechar
                  </button>
                </Drawer.Close>
              </div>
            </div>
            {description ? (
              <Drawer.Description className="small muted" style={{ margin: 0 }}>
                {description}
              </Drawer.Description>
            ) : (
              <Drawer.Description className="sr-only">{title}</Drawer.Description>
            )}
            {children}
          </div>
        </Drawer.Content>
      </Drawer.Portal>
    </Drawer.Root>
  );
}
