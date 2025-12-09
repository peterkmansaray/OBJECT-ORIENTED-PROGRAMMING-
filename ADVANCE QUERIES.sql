-- Function to get all overdue books
CREATE OR REPLACE FUNCTION get_overdue_books()
RETURNS TABLE (
    loan_id INTEGER,
    book_title TEXT,
    member_name TEXT,
    member_email TEXT,
    loan_date DATE,
    due_date DATE,
    days_overdue INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        l.id,
        b.title,
        m.name,
        m.email,
        l.loan_date,
        l.due_date,
        (CURRENT_DATE - l.due_date)::INTEGER
    FROM loan l
    JOIN book b ON l.book_id = b.id
    JOIN member m ON l.member_id = m.id
    WHERE l.return_date IS NULL 
      AND l.due_date < CURRENT_DATE
    ORDER BY l.due_date;
END;
$$ LANGUAGE plpgsql;

-- Usage
SELECT * FROM get_overdue_books();


-- trigger to update 
CREATE OR REPLACE FUNCTION update_loan_status()
RETURNS TRIGGER AS $$
BEGIN
    -- If return_date is set, mark as returned
    IF NEW.return_date IS NOT NULL THEN
        NEW.status = 'returned';
    -- If due_date is past and not returned, mark as overdue
    ELSIF NEW.due_date < CURRENT_DATE THEN
        NEW.status = 'overdue';
    ELSE
        NEW.status = 'active';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update status before insert or update
CREATE TRIGGER trg_update_loan_status
BEFORE INSERT OR UPDATE ON loan
FOR EACH ROW
EXECUTE FUNCTION update_loan_status();

-- join to combine books and authors
SELECT 
    b.id,
    b.title,
    a.name AS author,
    a.nationality,
    b.genre,
    b.published_year,
    b.copies_available,
    -- Count of current loans
    (SELECT COUNT(*) 
     FROM loan l 
     WHERE l.book_id = b.id AND l.return_date IS NULL) AS currently_borrowed,
    -- Total loans ever
    (SELECT COUNT(*) 
     FROM loan l 
     WHERE l.book_id = b.id) AS total_loans
FROM book b
LEFT JOIN author a ON b.author_id = a.id
ORDER BY b.title;


-- views for borrowed books
CREATE OR REPLACE VIEW vw_current_loans AS
SELECT 
    l.id AS loan_id,
    b.title AS book_title,
    a.name AS author,
    m.name AS member_name,
    m.email AS member_email,
    m.phone AS member_phone,
    l.loan_date,
    l.due_date,
    (l.due_date - CURRENT_DATE) AS days_remaining,
    CASE 
        WHEN l.due_date < CURRENT_DATE THEN 'OVERDUE'
        ELSE 'ACTIVE'
    END AS status
FROM loan l
JOIN book b ON l.book_id = b.id
LEFT JOIN author a ON b.author_id = a.id
JOIN member m ON l.member_id = m.id
WHERE l.return_date IS NULL
ORDER BY l.due_date;

-- Usage 
SELECT * FROM vw_current_loans;







