import React from 'react';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import useDialogAccessibility from './useDialogAccessibility';

function DialogHarness({ onClose }) {
  const dialogRef = useDialogAccessibility(true, onClose);
  return (
    <div>
      <button id="outside">Open dialog</button>
      <section ref={dialogRef} role="dialog" tabIndex="-1">
        <button id="first">First</button>
        <button id="last">Last</button>
      </section>
    </div>
  );
}

describe('useDialogAccessibility', () => {
  let root;
  let container;
  let onClose;

  beforeEach(() => {
    window.IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
    onClose = jest.fn();
    const outside = document.createElement('button');
    outside.id = 'previous-focus';
    document.body.appendChild(outside);
    outside.focus();
    act(() => root.render(<DialogHarness onClose={onClose} />));
  });

  afterEach(() => {
    if (root) act(() => root.unmount());
    root = null;
    container.remove();
    document.getElementById('previous-focus')?.remove();
  });

  test('moves focus inside the dialog and restores it when the dialog closes', async () => {
    await act(async () => {
      await new Promise((resolve) => {
        const requestFrame = window.requestAnimationFrame || ((callback) => window.setTimeout(callback, 0));
        requestFrame(resolve);
      });
    });

    expect(document.activeElement).toBe(document.getElementById('first'));
    act(() => root.unmount());
    root = null;
    expect(document.activeElement).toBe(document.getElementById('previous-focus'));
  });

  test('closes on Escape and traps Tab at the dialog boundary', () => {
    const last = document.getElementById('last');
    const first = document.getElementById('first');
    last.focus();
    const tab = new KeyboardEvent('keydown', { key: 'Tab', bubbles: true });
    act(() => document.dispatchEvent(tab));
    expect(document.activeElement).toBe(first);

    act(() => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })));
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
