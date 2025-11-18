// public/javascript.js

// This function will run automatically when the page loads
window.onload = async function() {
    try {
        // Fetch the list of industries from our new endpoint
        const response = await fetch('/api/industries');
        if (!response.ok) {
            console.error("Failed to fetch industries");
            return;
        }
        
        const industries = await response.json();
        const select = document.getElementById('industry-select');
        
        // Clear any hard-coded options
        select.innerHTML = ''; 

        // Create a new <option> element for each industry and add it to the dropdown
        industries.forEach(industry => {
            const option = document.createElement('option');
            option.value = industry;
            option.textContent = industry;
            select.appendChild(option);
        });

    } catch (error) {
        console.error("Error fetching industries:", error);
    }
};

async function fetchQuestions() {
    const select = document.getElementById('industry-select');
    const industry = select.value;
    const list = document.getElementById('questions-list');
    const title = document.getElementById('discovery-title'); // Get the title element
    
    list.innerHTML = '<li>Loading...</li>';
    title.textContent = "Discovery Questions:"; // Reset title

    try {
        // Change this line to call the /api/search endpoint
        const response = await fetch(`/api/search?industry=${industry}`);
        
        if (!response.ok) {
            const errorData = await response.json();
            list.innerHTML = `<li>Error: ${errorData.detail}</li>`;
            return;
        }
        
        const data = await response.json();

        // Check if the result was from a similar industry
        if (data.similarTo) {
            title.textContent = `Showing questions for '${data.industryKeyword}' (similar to your search for '${data.similarTo}')`;
        }
        
        list.innerHTML = '';
        data.questions.forEach(q => {
            const li = document.createElement('li');
            li.textContent = q;
            list.appendChild(li);
        });

    } catch (error) {
        console.error("Fetch error:", error);
        list.innerHTML = '<li>Could not fetch questions. Is the server running?</li>';
    }
}

async function addIndustry(event) {
    event.preventDefault();
    
    const keywordInput = document.getElementById('new-industry-keyword');
    const questionsInput = document.getElementById('new-questions');
    const keyword = keywordInput.value;
    const questionsArray = questionsInput.value.split('\n').filter(q => q.trim() !== '');

    // First, try to UPDATE the record using a PUT request
    try {
            const updatePayload = { questions: questionsArray }; // Create the payload object
            const updateResponse = await fetch(`/api/questions/${keyword}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updatePayload) // Send the new payload object
        });

        if (updateResponse.ok) {
            alert(`Successfully updated industry: ${keyword}`);
            keywordInput.value = '';
            questionsInput.value = '';
            return; // Exit the function if update was successful
        }

        // If the update failed because the record was not found (404),
        // then we proceed to CREATE it with a POST request.
        if (updateResponse.status !== 404) {
            const errorData = await updateResponse.json();
            alert(`Error updating: ${errorData.detail}`);
            return;
        }

    } catch (error) {
        console.error("Update error:", error);
        alert('An error occurred during the update attempt.');
        return;
    }

    // If the PUT request resulted in a 404, create a NEW record using POST
    try {
        const createPayload = {
            industryKeyword: keyword,
            questions: questionsArray
        };

        const createResponse = await fetch('/api/questions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(createPayload)
        });

        if (!createResponse.ok) {
            const errorData = await createResponse.json();
            alert(`Error creating: ${errorData.detail}`);
            return;
        }

        alert(`Successfully created new industry: ${keyword}`);
        keywordInput.value = '';
        questionsInput.value = '';

    } catch (error) {
        console.error("Create error:", error);
        alert('An error occurred while creating the new industry.');
    }
}