%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%
%          Document class for Knowdive internal reports
%
%  author: Pierre Andrews (andrews@disi.unitn.it)
%  version: 1.0
%  release: 11/05/2009
%
%  Usage Example:
% \documentclass{knowdive}

% \title{This is a test}
% \docdata{08.10.27.v00.r02}

% \author{Pierre Andrews \and Alice Bob \and Mr Tee}

% \revisionhistory{
%       \revision{0.1}{26.09.80}{Pierre Andrews}{Some changes}
%       \revision{0.2}{26.09.80}{Pierre Andrews}{Lorem ipsum dolor sit amet, consectetur adipiscing elit. Suspendisse eget urna mauris. Phasellus interdum semper ligula ac dictum. Donec ut.}
% }

% \internalreferences{
% \reference{ref1}
% \reference{ref2}
% }

% \begin{document}
% \maketitle
%
%  Put the usual latex stuff here
%
% \end{document}
%
% Special Preamble Commands:
%  - \author is the usual author macro, you can have multiple authors
%     by separating them by \and
%  - \docdata is the identifier of the document
%  - \revisionhistory defines a block of revisions of the document, it
%  should contain \revision items
%    * \revision{a}{b}{c}{d} defines a revion. (a) is the version
%    number, (b) is a data, (c) is the author name, (d) is a
%    description. Can be multiline
%  - \internalreferences defines a block of references to internal
%  documents, it should contain \reference items
%     * \reference is a reference item, it takes one parameter that
%     should be the formated reference.
% 
% you have to call \maketitle after \begin{document} to create the
% title page.
%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
\ProvidesClass{knowdive}




\LoadClass[11pt,titlepage]{article}

\usepackage{fontspec}
\setsansfont{Liberation Sans}
\setmainfont{Liberation Sans}
\large

\RequirePackage{graphicx}
\RequirePackage{tabularx}


\RequirePackage[left=2cm,top=2cm,right=2cm]{geometry}

\RequirePackage{setspace}
\onehalfspacing

\def\docdata#1{\gdef\@docdata{#1}}
\def\revisionhistory#1{\gdef\@revisionhistory{\noindent{\normalfont\Large\bfseries
      Revision History:}\\[.5cm]\noindent\begin{revisionhistoryX} #1 \end{revisionhistoryX}}}
\def\internalreferences#1{\gdef\@internalreferences{{\normalfont\Large\bfseries
      References to existing KnowDive internal reports:}\\\begin{itemize}#1\end{itemize}}}

\def\and{\\&}

\def\@title{}
\def\@author{}
\def\@docdata{\today}
\def\@revisionhistory{}
\def\@internalreferences{}

\newenvironment{revisionhistoryX}{
\singlespacing
  \noindent\tabularx{\textwidth}{|>{\raggedright\arraybackslash}p{.10\textwidth}|>{\raggedright\arraybackslash}p{.24\textwidth}|>{\raggedright\arraybackslash}X|}
    \hline
    \textbf{Revision}&\textbf{Author / responsibility}&\textbf{Description of Changes}\\\hline
}{
  \endtabularx
\doublespacing
}

\newcommand{\revision}[3]{#1\protect&#2\protect&#3\\\hline}

\newcommand{\reference}[1]{\protect\item #1}


\setcounter{secnumdepth}{4}
\pagenumbering{arabic}

\renewcommand{\contentsname}{Index:}


\def\maketitle{\begin{titlepage}%
%  \begin{center}
%  \end{center}

\begin{figure}[h]
    \centering
    \includegraphics[width=2.5cm]{num.jpg}
\end{figure}

\begin{center}%
% Upper part of the page
 \textnormal{Department of Information and Computer Science}\\[.5cm]% 
 \textnormal{\Large National University of Mongolia}\\[0.5cm]% 
% % Title
\vfill%
{ \Huge \bfseries\@title}\\[1.5cm]%
%\hrulefill\\[3.5cm]%
 \begin{tabular*}{\textwidth}{@{}p{.44\textwidth}p{.53\textwidth}@{}}
   Document Data:\hfill&Reference Persons:\\\hline%
\parbox[t]{.44\textwidth}{\@docdata}&\parbox[t]{.53\textwidth}{\@author} \\%
\end{tabular*}%
 \end{center}%
\medskip\noindent\RepoCover\par
\vfill%
Ulaanbaatar, Mongolia\\[.5cm]%
%
 \begin{singlespace}
   \small{\noindent Prepared using the supplied Producer report template for the Knowledge Graph Engineering course (ICSI500), National University of Mongolia, developed from the University of Trento KnowDive course. Third-party resources retain their original rights and attribution. No new licence is asserted for third-party content.}
 \end{singlespace}

%
\newpage%
\pagenumbering{roman}\pagestyle{frontmatter}\thispagestyle{frontmatter}
\tableofcontents%
\clearpage
\@revisionhistory\par%
%\@internalreferences%
\clearpage%
\end{titlepage}%
}
