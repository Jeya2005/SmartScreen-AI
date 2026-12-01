import { render, screen } from '@testing-library/react';
import { CandidateHero } from '../src/components/single-screening/CandidateHero';

const baseProps = {
  name: 'Sample Candidate',
  role: 'Python Developer',
};

describe('CandidateHero experimental warning', () => {
  it('renders the predicted role chip without a warning when no experimental flag is present', () => {
    render(<CandidateHero {...baseProps} />);
    expect(screen.getByText('Python Developer')).toBeInTheDocument();
    expect(screen.queryByText(/EXPERIMENTAL/i)).not.toBeInTheDocument();
  });

  it('renders the experimental warning chip when the backend supplies a flag', () => {
    render(
      <CandidateHero
        {...baseProps}
        experimentalFlag="EXPERIMENTAL (synthetic-only, no real test coverage)"
      />
    );
    expect(screen.getByText('Python Developer')).toBeInTheDocument();
    expect(
      screen.getByText('EXPERIMENTAL (synthetic-only, no real test coverage)')
    ).toBeInTheDocument();
  });

  it('does not render an empty warning chip when the flag is an empty string', () => {
    render(<CandidateHero {...baseProps} experimentalFlag="" />);
    expect(screen.queryByText(/EXPERIMENTAL/i)).not.toBeInTheDocument();
  });
});