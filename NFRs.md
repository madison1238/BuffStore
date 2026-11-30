NFR-01: Security
The system shall protect user credentials by securely hashing passwords using an industry-standard password hashing algorithm and shall protect authenticated sessions against unauthorized access.

NFR-02: Authorization and Access Control
The system shall enforce role-based access control on all protected backend routes and operations, ensuring customers cannot access administrative functionality.

NFR-03: Data Integrity
The system shall maintain accurate inventory and order records by using atomic database transactions during checkout, preventing overselling, duplicate order processing, and negative inventory quantities.

NFR-04: Usability
The system shall provide a consistent, intuitive interface with clear navigation, readable text, meaningful error messages, and feedback for successful and unsuccessful operations.
NFR-05: Reliability and Availability
The system shall preserve successfully committed customer orders and inventory updates if an application error occurs after the transaction has been completed.

NFR-06: Compatibility and Responsiveness
The system shall support modern desktop and mobile web browsers and provide responsive layouts that allow customers and administrators to use the application on different screen sizes.

NFR-07: Maintainability
The system shall organize its frontend, backend, database operations, and business logic into modular components to support future maintenance, testing, and feature expansion.
