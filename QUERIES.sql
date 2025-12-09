-- book availability
SELECT 
    b.id,
    b.title,
    a.name AS author,
    b.isbn,
    b.genre,
    b.copies_available,
    CASE 
        WHEN b.copies_available > 0 THEN 'Available'
        ELSE 'Out of Stock'
    END AS availability_status
FROM book b
LEFT JOIN author a ON b.author_id = a.id
ORDER BY b.title;


-- book by author
SELECT 
    b.id,
    b.title,
    b.isbn,
    b.publisher,
    b.published_year,
    b.genre,
    b.copies_available
FROM book b
WHERE b.author_id = 1 
ORDER BY b.title;


--track books
SELECT 
    b.title AS book_title,
    a.name AS author,
    m.name AS member_name,
    m.email AS member_email,
    l.loan_date,
    l.due_date,
    CASE 
        WHEN l.return_date IS NULL THEN 
            CASE 
                WHEN l.due_date < CURRENT_DATE THEN 'Overdue'
                ELSE 'Active'
            END
        ELSE 'Returned'
    END AS loan_status,
    CASE 
        WHEN l.return_date IS NULL AND l.due_date < CURRENT_DATE 
        THEN (CURRENT_DATE - l.due_date) || ' days overdue'
        WHEN l.return_date IS NULL 
        THEN (l.due_date - CURRENT_DATE) || ' days remaining'
        ELSE 'Already returned'
    END AS status_detail
FROM loan l
JOIN book b ON l.book_id = b.id
JOIN author a ON b.author_id = a.id
JOIN member m ON l.member_id = m.id
WHERE l.return_date IS NULL
ORDER BY l.due_date;