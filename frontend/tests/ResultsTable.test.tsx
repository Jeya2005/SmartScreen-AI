import { render, screen } from '@testing-library/react';
import { ResultsTable } from '../src/components/batch-screening/ResultsTable';
import type { ScreeningResponse } from '../src/types';

const mockResults: ScreeningResponse[] = [
  {
    rank: 1,
    filename: 'B.pdf',
    name: 'Candidate B',
    predicted_category: 'Strong Fit',
    confidence: 90,
    jd_match_score: 95,
    skills: { technical: ['Python', 'React'] },
    matched_skills: ['Python'],
    missing_skills: [],
    explanation: [{ feature: 'Python', value: 0.9 }],
    experience: { total_years: 5, level: 'Senior', raw_matches: [], details: [] },
    education: [{ degree: 'BS', institution: 'MIT', year: 2018 }],
    full_text: '...',
  },
  {
    rank: 2,
    filename: 'C.pdf',
    name: 'Candidate C',
    predicted_category: 'Potential Fit',
    confidence: 50,
    jd_match_score: 60,
    skills: { technical: ['Java'] },
    matched_skills: ['Java'],
    missing_skills: [],
    explanation: [{ feature: 'Java', value: 0.5 }],
    experience: { total_years: 3, level: 'Mid', raw_matches: [], details: [] },
    education: [{ degree: 'BS', institution: 'Stanford', year: 2020 }],
    full_text: '...',
  },
  {
    rank: 3,
    filename: 'A.pdf',
    name: 'Candidate A',
    predicted_category: 'Weak Fit',
    confidence: 20,
    jd_match_score: 30,
    skills: { technical: ['C++'] },
    matched_skills: ['C++'],
    missing_skills: [],
    explanation: [{ feature: 'C++', value: 0.2 }],
    experience: { total_years: 1, level: 'Junior', raw_matches: [], details: [] },
    education: [{ degree: 'BS', institution: 'UC Berkeley', year: 2022 }],
    full_text: '...',
  },
];

const mockProps = {
  results: mockResults,
  sortBy: 'rank' as const,
  onSortChange: vi.fn(),
  onExplainRanking: vi.fn(),
};

describe('ResultsTable', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('displays filenames in ranked order (not upload order)', () => {
    render(<ResultsTable {...mockProps} />);

    const rows = screen.getAllByRole('row');
    // Header row + 3 data rows
    expect(rows).toHaveLength(4);

    // Rank 1 should show B.pdf (highest score)
    expect(screen.getByText('B.pdf')).toBeInTheDocument();

    // Rank 2 should show C.pdf
    expect(screen.getByText('C.pdf')).toBeInTheDocument();

    // Rank 3 should show A.pdf (lowest score)
    expect(screen.getByText('A.pdf')).toBeInTheDocument();

    // Verify order in the table: B.pdf first, then C.pdf, then A.pdf
    const filenames = screen.getAllByText(/[A-C]\.pdf/);
    expect(filenames[0]).toHaveTextContent('B.pdf');
    expect(filenames[1]).toHaveTextContent('C.pdf');
    expect(filenames[2]).toHaveTextContent('A.pdf');
  });

  it('displays correct rank numbers', () => {
    render(<ResultsTable {...mockProps} />);

    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });

  it('displays correct JD match scores', () => {
    render(<ResultsTable {...mockProps} />);

    // JD match score is rendered as number + % in separate elements
    expect(screen.getByText('95')).toBeInTheDocument();
    expect(screen.getByText('60')).toBeInTheDocument();
    expect(screen.getByText('30')).toBeInTheDocument();
  });

  it('handles results without filename', () => {
    const resultsWithoutFilename: ScreeningResponse[] = [
      {
        rank: 1,
        name: 'Candidate',
        predicted_category: 'Strong Fit',
        confidence: 90,
        jd_match_score: 95,
        skills: {},
        matched_skills: [],
        missing_skills: [],
        explanation: [],
        experience: { total_years: 5, level: 'Senior', raw_matches: [], details: [] },
        education: [],
        full_text: '...',
      },
    ];

    render(<ResultsTable {...mockProps} results={resultsWithoutFilename} />);
    expect(screen.getByText('Unknown')).toBeInTheDocument();
  });

  it('calls onExplainRanking when help button is clicked', () => {
    render(<ResultsTable {...mockProps} />);

    const helpButtons = screen.getAllByLabelText(/explain why/i);
    expect(helpButtons).toHaveLength(3);

    // Click the first help button
    helpButtons[0].click();
    expect(mockProps.onExplainRanking).toHaveBeenCalledWith(mockResults[0]);
  });

  it('shows correct category chips', () => {
    render(<ResultsTable {...mockProps} />);

    // Category appears in both candidate row and chip - use getAllByText
    expect(screen.getAllByText('Strong Fit')).toHaveLength(2);
    expect(screen.getAllByText('Potential Fit')).toHaveLength(2);
    expect(screen.getAllByText('Weak Fit')).toHaveLength(2);
  });
});