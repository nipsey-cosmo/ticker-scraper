import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import Masthead from './Masthead';

const letters = (container: HTMLElement) =>
  Array.from(container.querySelectorAll('span[aria-hidden="true"]'));

describe('Masthead', () => {
  it('still reads as "Stock Pulse" to assistive tech', () => {
    render(<Masthead flicker />);
    expect(screen.getByText('Stock Pulse')).toBeInTheDocument();
  });

  it('renders one span per character', () => {
    const { container } = render(<Masthead flicker={false} />);
    expect(letters(container)).toHaveLength('Stock Pulse'.length);
  });

  it('flickers every letter when grading is on', () => {
    const { container } = render(<Masthead flicker />);
    const spans = letters(container);

    expect(spans).not.toHaveLength(0);
    expect(spans.every((s) => s.classList.contains('animate-rgb-flicker'))).toBe(true);
  });

  it('gives each letter its own timing so they are out of phase', () => {
    const { container } = render(<Masthead flicker />);
    const delays = letters(container).map(
      (s) => (s as HTMLElement).style.getPropertyValue('--flicker-delay'),
    );

    expect(delays.every(Boolean)).toBe(true);
    expect(new Set(delays).size).toBeGreaterThan(1);
  });

  it('is black and static when grading is off', () => {
    const { container } = render(<Masthead flicker={false} />);
    const spans = letters(container);

    expect(spans.every((s) => s.classList.contains('animate-rgb-flicker'))).toBe(false);
    expect(
      spans.every((s) => (s as HTMLElement).style.color === 'rgb(0, 0, 0)'),
    ).toBe(true);
    expect(
      spans.every((s) => !(s as HTMLElement).style.getPropertyValue('--flicker-delay')),
    ).toBe(true);
  });

  it('falls back to black underneath the animation', () => {
    const { container } = render(<Masthead flicker />);
    expect(
      letters(container).every((s) => (s as HTMLElement).style.color === 'rgb(0, 0, 0)'),
    ).toBe(true);
  });
});
