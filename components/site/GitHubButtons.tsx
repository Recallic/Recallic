/* Star / fork on GitHub, for the first screen. GitHub only lets a visitor star or fork on github.com itself
   (signed in), so these open the repo page (Star button top right) and GitHub's fork page directly.
   No star count on purpose: it would be fetched from GitHub's API on every visit, and a small count reads badly. */
export const REPO = "https://github.com/Recallic/Recallic";

export function GitHubMark() {
    return (
        <svg aria-hidden="true" viewBox="0 0 16 16" width="16" height="16" fill="currentColor">
            <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
        </svg>
    );
}

export function StarIcon() {
    return (
        <svg aria-hidden="true" viewBox="0 0 16 16" width="15" height="15" fill="currentColor">
            <path d="M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25z" />
        </svg>
    );
}

const pill = "inline-flex h-10 items-center gap-2 rounded-full border border-line bg-paper px-4 text-[15px] text-ink transition-colors hover:border-accent hover:text-accent";

export function GitHubButtons({ className = "" }: { className?: string }) {
    return (
        <div className={`flex flex-wrap items-center justify-center gap-3 ${className}`}>
            <a href={REPO} target="_blank" rel="noopener noreferrer" className={pill} data-track="github_star_click">
                <GitHubMark /> <StarIcon /> Star on GitHub
            </a>
            <a href={`${REPO}/fork`} target="_blank" rel="noopener noreferrer" className={pill} data-track="github_fork_click">
                <GitHubMark /> Fork
            </a>
        </div>
    );
}
